import base64
import io
import json
import logging
import os
import re
import sys
import threading
import types
from pathlib import Path

import transformers
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from huggingface_hub import snapshot_download  # تم الاستبدال: استخدام Hugging Face بدل Kaggle

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

MAX_REQUEST_BYTES = 32 * 1024 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_PROMPT_CHARS = 12000


# تم التعديل: تحميل الـ bundle من Hugging Face repo بدل Kaggle
def _download_bundle():
    repo_id = os.environ.get("ONYX_HF_REPO_ID", "ONYX-APP-AI/onyx-code-figma")
    revision = os.environ.get("ONYX_HF_REVISION")
    hf_token = os.environ.get("HF_TOKEN")
    logger.info("Downloading model bundle from Hugging Face: %s", repo_id)
    local_dir = snapshot_download(
        repo_id=repo_id,
        repo_type="model",
        revision=revision,
        token=hf_token,
    )
    return Path(local_dir)


# تم التعديل: الاعتماد على ONYX_MODEL_PATH إذا موجود أو التحميل من Hugging Face مباشرة
def _resolve_model_bundle_path():
    configured_path = os.environ.get("ONYX_MODEL_PATH")
    if configured_path:
        bundle_path = Path(configured_path)
        if not bundle_path.is_dir():
            raise FileNotFoundError(f"ONYX_MODEL_PATH is not a directory: {bundle_path}")
        return bundle_path

    return _download_bundle()


def _load_designer_module(bundle_path=None):
    code_paths = []
    if bundle_path is not None:
        code_paths.append(Path(bundle_path) / "onyx_code.py")
    code_paths.append(Path(__file__).with_name("onyx_code.py"))
    code_path = next((path for path in code_paths if path.is_file()), None)
    if code_path is None:
        checked_paths = ", ".join(str(path) for path in code_paths)
        raise FileNotFoundError(f"Designer module not found. Checked: {checked_paths}")

    captured_html = []
    missing = object()
    original_ipython = sys.modules.get("IPython", missing)
    original_ipython_display = sys.modules.get("IPython.display", missing)

    class MockHTML:
        def __init__(self, data=None, **kwargs):
            self.data = data or ""

    def mock_display(*objects, **kwargs):
        for obj in objects:
            data = getattr(obj, "data", None)
            if isinstance(data, str):
                captured_html.append(data)
            elif isinstance(obj, str):
                captured_html.append(obj)

    ipython_pkg = types.ModuleType("IPython")
    ipython_display = types.ModuleType("IPython.display")
    ipython_display.HTML = MockHTML
    ipython_display.display = mock_display
    ipython_display.display_html = mock_display
    ipython_display.clear_output = lambda *args, **kwargs: None
    ipython_display.Javascript = lambda *args, **kwargs: MockHTML()
    ipython_pkg.display = ipython_display
    sys.modules["IPython"] = ipython_pkg
    sys.modules["IPython.display"] = ipython_display
    sys.path.insert(0, str(code_path.parent))
    try:
        import onyx_code

        onyx_code.launch_designer(show_notebook_controls=False)
    finally:
        for module_name, original_module in (
            ("IPython", original_ipython),
            ("IPython.display", original_ipython_display),
        ):
            if original_module is missing:
                sys.modules.pop(module_name, None)
            else:
                sys.modules[module_name] = original_module

    if not captured_html:
        raise RuntimeError("onyx_code.py did not render the designer HTML.")
    return onyx_code, captured_html[-1]


model_bundle_path = _resolve_model_bundle_path()
onyx_code, html_content = _load_designer_module(model_bundle_path)
logger.info("Loading the bundled Qwen coder model from %s", model_bundle_path)
model, tokenizer = onyx_code.load_model(str(model_bundle_path), load_in_8bit=True)
generation_lock = threading.Lock()

app = FastAPI(title="ONYX AI Designer")


def _normalize_references(raw_references):
    if not isinstance(raw_references, list):
        raise ValueError("References must be a list.")
    if len(raw_references) > 4:
        raise ValueError("Upload up to 4 reference images.")

    from PIL import Image, ImageOps

    references = []
    for index, raw in enumerate(raw_references):
        if not isinstance(raw, dict):
            raise ValueError("A reference image entry is invalid.")
        data_uri = raw.get("data_uri", "")
        match = re.fullmatch(
            r"data:image/(?:jpeg|png|webp);base64,([A-Za-z0-9+/=]+)",
            data_uri if isinstance(data_uri, str) else "",
        )
        if not match:
            raise ValueError("Reference images must be JPEG, PNG, or WebP data URLs.")

        try:
            image_bytes = base64.b64decode(match.group(1), validate=True)
        except ValueError as exc:
            raise ValueError("A reference image is not valid base64.") from exc
        if len(image_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Each reference image must be 5 MB or smaller.")

        try:
            with Image.open(io.BytesIO(image_bytes)) as source:
                if source.width * source.height > 40000000:
                    raise ValueError("A reference image has too many pixels.")
                image = ImageOps.exif_transpose(source).convert("RGB")
                image.thumbnail((1280, 1280))
                encoded = io.BytesIO()
                image.save(encoded, format="JPEG", quality=82, optimize=True)
        except ValueError:
            raise
        except (OSError, Image.DecompressionBombError) as exc:
            raise ValueError("A reference image could not be decoded.") from exc

        references.append({
            "id": "asset_" + str(index + 1),
            "name": str(raw.get("name") or ("reference_" + str(index + 1)))[:100],
            "data_uri": "data:image/jpeg;base64,"
            + base64.b64encode(encoded.getvalue()).decode("ascii"),
        })
    return references


@app.get("/", response_class=HTMLResponse)
def read_root():
    return html_content


@app.get("/health")
def health_check():
    return {
        "coder_model_loaded": model is not None and tokenizer is not None,
        "coder_model_path": str(model_bundle_path),
        "transformers_version": transformers.__version__,
        "html_length": len(html_content),
    }


@app.post("/generate-design")
async def generate_design(request: Request):
    body = await request.body()
    if len(body) > MAX_REQUEST_BYTES:
        raise HTTPException(status_code=413, detail="The request is too large.")
    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="The request body must be valid JSON.") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="The request body must be a JSON object.")

    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise HTTPException(status_code=400, detail="Enter a design description.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise HTTPException(status_code=413, detail="The prompt is too long.")

    try:
        references = _normalize_references(payload.get("references", []))
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    def run_generation():
        with generation_lock:
            return onyx_code.generate_design_json(
                model,
                tokenizer,
                prompt,
                references=references,
            )

    try:
        return await run_in_threadpool(run_generation)
    except ValueError as exc:
        logger.warning("AI design generation returned invalid output: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("AI design generation failed")
        raise HTTPException(
            status_code=500,
            detail="AI design generation failed. Check the Space logs for details.",
        ) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=7860)