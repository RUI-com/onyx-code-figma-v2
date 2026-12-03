<div align="center">
<img width="2000" height="400" alt="onyx-code-figma (1)" src="https://github.com/user-attachments/assets/eb2e95bc-e21c-4c80-a2bd-bde55f884131" />

# ONYX-CODE-FIGMA

**AI-native UI/UX design workspace: describe an app, get editable screens, an interactive prototype, and Flutter / Angular / HTML-CSS code.**

[![Hugging Face Model](https://img.shields.io/badge/🤗%20Model-ONYX--APP--AI%2Fonyx--code--figma-yellow)](https://huggingface.co/ONYX-APP-AI/onyx-code-figma)
[![Live Demo](https://img.shields.io/badge/🚀%20Live%20Demo-Hugging%20Face%20Space-blue)](https://huggingface.co/spaces/ONYX-APP/onyx_figma_code)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Paper](https://img.shields.io/badge/Paper-Technical%20Report%20(v2)-red)](paper/ONYX-CODE-FIGMA_V2_Research_Paper.pdf)

[Live Demo](https://huggingface.co/spaces/ONYX-APP/onyx_figma_code) ·
[Model Card](https://huggingface.co/ONYX-APP-AI/onyx-code-figma) ·
[Research Paper](paper/ONYX-CODE-FIGMA_V2_Research_Paper.pdf) ·
[SemiUI](https://github.com/HamzaBaghdadi/SemiUI) ·
[Coder](https://github.com/HamzaBaghdadi/coder)

</div>

---

## Overview

ONYX-CODE-FIGMA combines a lightweight code language model (**Qwen2.5-Coder-1.5B-Instruct**) with **Onyx Designer**, a Figma-inspired visual editor. Version 2 turns the designer into an AI-native workspace:

- **AI Design**: write a prompt (Arabic supported), get a complete multi-screen design.
- **Interactive Prototype**: connect screens, add transitions, preview in a device frame.
- **Multi-framework code**: HTML5/CSS, Angular, and Flutter/Dart from the same design.
- **Built-in code editor**: edit generated code and see the result on the canvas.
- **SemiUI**: Angular component library integrated next to the canvas.
- **Lightweight**: about 1 to 6 GB RAM observed on the hosted Space, no measurable GPU or CPU load.

## Screenshots

### AI Design: prompt to UI
Prompt: *"Design a clothing store app"* with `@` properties for background (white) and buttons (red). Five screens were generated.

![AI Design](assets/ai-design.png)

### Interactive Prototyping
Frames connected with slide transitions and a live device preview.

![Prototype](assets/prototype.png)

### Built-in code editor (Flutter shown)
![Code editor](assets/code-editor.png)

### SemiUI components for Angular
![SemiUI](assets/semiui.png)

### Resource usage

<img src="assets/resources.png" width="360" alt="Resource monitor: CPU 0%, RAM 1/16 GB">

## What's new in v2

| Aspect | v1 | v2 |
|---|---|---|
| Model hosting | Kaggle Hub | Hugging Face Hub |
| Design creation | Manual drag-and-drop | Natural-language prompt + manual editing |
| Prototyping | Per-frame animations | Flow graph, interactions, live preview |
| Code targets | HTML/CSS | HTML5/CSS, Angular, Flutter |
| Code panel | Read and copy | Editable, synchronized with canvas |
| Components | Toolbar + Font Awesome | Adds SemiUI |

## How it works

```
Prompt (+ optional reference images)
        │
        ▼
Qwen2.5-Coder-1.5B-Instruct  →  structured UI definition (frames + elements)
        │
        ▼
Onyx Designer canvas  →  edit layers, style, prototype flow
        │
        ▼
Exporter  →  HTML5/CSS  |  Angular (+ SemiUI)  |  Flutter/Dart
```

## Quick start

### Option A: Live demo
Open the [Hugging Face Space](https://huggingface.co/spaces/ONYX-APP/onyx_figma_code), wait for the model to load, enter a prompt, then edit, prototype, and export.

### Option B: Self-host

```bash
git clone https://github.com/<your-username>/onyx-code-figma.git
cd onyx-code-figma
pip install -r requirements.txt
python app.py        # serves on http://0.0.0.0:7860
```

> `app.py` and `requirements.txt` come from the model/Space files. Copy them from the [Space Files tab](https://huggingface.co/spaces/ONYX-APP/onyx_figma_code/tree/main) into this repository before running.

Environment variables:

| Variable | Purpose |
|---|---|
| `ONYX_HF_REPO_ID` | Hugging Face model repo (default `ONYX-APP-AI/onyx-code-figma`) |
| `ONYX_HF_REVISION` | Optional revision |
| `HF_TOKEN` | Access token, when required |
| `ONYX_MODEL_PATH` | Local model bundle directory (skips download) |

### API

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Onyx Designer interface |
| `/health` | GET | Model/tokenizer load status |
| `/generate-design` | POST | Generate a design from `prompt` and optional `references` |

Live demo limits: prompt up to 12,000 characters; up to 4 reference images (JPEG, PNG, WebP; 5 MB each).

## Model

| Property | Value |
|---|---|
| Backbone | Qwen2.5-Coder-1.5B-Instruct (decoder-only Transformer) |
| Layers / hidden size | 28 / 1,536 |
| Attention | 12 Q heads / 2 KV heads (GQA) |
| Context | 32K (128K with YaRN) |
| Quantization | 8-bit (`bitsandbytes`) |
| License | Apache 2.0 |

## Limitations

- A 1.5B model can need manual corrections on complex or very long prompts.
- Generated code is a starting point; review and test before production use.
- Resource figures come from one hosted configuration and may differ on your hardware.
- The paper is descriptive; it has no quantitative benchmark of design or code quality yet.

## Repository structure

```
onyx-code-figma/
├── README.md
├── LICENSE
├── assets/            # screenshots used in this README
└── paper/             # technical research paper (PDF and DOCX)
└── how use/
```

## Citation

```bibtex
@techreport{onyx_code_figma_v2_2026,
  title        = {ONYX-CODE-FIGMA Version 2: An AI-Native Design Workspace},
  author       = {{Onyx Chat AI}},
  year         = {2026},
  month        = {12},
  howpublished = {\url{https://huggingface.co/ONYX-APP-AI/onyx-code-figma}}
}
```

## Acknowledgements

Built on [Qwen2.5-Coder](https://arxiv.org/abs/2409.12186) (Alibaba Qwen team). UI components by [SemiUI](https://github.com/HamzaBaghdadi/SemiUI); editor by [Coder](https://github.com/HamzaBaghdadi/coder).

## License

Released under the [Apache License 2.0](LICENSE).
