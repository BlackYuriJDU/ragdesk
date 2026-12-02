# StudyRAG

**Chat with your own notes.** Upload PDFs, slides, Word files, scans or phone photos of handwritten notes; ask questions in plain language and get exam-ready answers written *only* from your documents, with every claim linked to the exact file and page.

Built for students with a semester's worth of material, but it works for any document collection.

- **Upload anything**: PDF, DOCX, PPTX/PPT, TXT/MD, images, or a `.zip` of whole folders. Scanned pages and photos are OCR'd automatically.
- **Collections**: group documents (e.g. *Semester 5*, *Operating Systems*) and search one or all of them.
- **Cited answers**: numbered citations open the source passage, so you can check every answer.
- **Image questions**: attach or paste a photo of a question; the text is read with OCR (or sent straight to a vision model).
- **Answer length**: short (2–3 marks), medium (5 marks) or long (10 marks).
- **Bring any LLM**: anything with an OpenAI-compatible API: Ollama on your laptop, a free GPU on Kaggle, OpenAI, OpenRouter, Groq and more.
- **Private by default**: documents and the search index stay on your machine. Only the question and the retrieved passages are sent to the LLM you configure.

```
                  ┌────────────────────────────── your machine ──────────────────────────────┐
 upload ───────►  │ extract text ─► OCR scans/photos ─► chunk ─► embed (bge-m3) ─► index     │
                  │                                                                 │        │
 question ─────►  │ embed question ─► top-k passages ───────────────────────────────┘        │
 (text or image)  │        │                                                                 │
                  └────────┼─────────────────────────────────────────────────────────────────┘
                           ▼
              any OpenAI-compatible LLM  ─►  streamed answer with [1] [2] citations
        (Ollama · Kaggle vLLM · OpenAI · ...)
```

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/<you>/studyrag.git
cd studyrag
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # Windows: copy .env.example .env
```

Point `.env` at a language model (see [Choosing an LLM](#choosing-an-llm)), then:

```bash
python run.py
```

Open **http://localhost:8000**, drop some documents into the sidebar, and ask away.

The first start downloads the embedding model (`BAAI/bge-m3`, ~2.3 GB). The first image or scanned page downloads the OCR model (~100 MB).

## Choosing an LLM

StudyRAG talks to any `/v1/chat/completions` endpoint. Set these in `.env`:

| Option | `LLM_BASE_URL` | `LLM_MODEL` | Notes |
|---|---|---|---|
| **Ollama** (local, free) | `http://localhost:11434/v1` | `qwen3:8b`, `llama3.1:8b`, ... | Needs a decent GPU or Apple Silicon for good speed. |
| **Kaggle** (free GPUs) | URL printed by the notebook | `studyrag-llm` | Runs Qwen3-32B on 2× T4. See below. |
| **OpenAI** | `https://api.openai.com/v1` | `gpt-4o-mini` | Set `LLM_API_KEY`. Supports `LLM_VISION=true`. |
| **OpenRouter / Groq / Together** | their base URL | any listed model | Set `LLM_API_KEY`. |

For Qwen3 models on Ollama or vLLM, add the line below to skip the slow "thinking" phase:

```
LLM_EXTRA_BODY={"chat_template_kwargs": {"enable_thinking": false}}
```

### Free 32B model on Kaggle

[`notebooks/kaggle_llm_server.ipynb`](notebooks/kaggle_llm_server.ipynb) serves `Qwen/Qwen3-32B-AWQ` with vLLM on Kaggle's free 2× T4 GPUs and exposes it through a Cloudflare tunnel, protected by a random API key.

1. Import the notebook on Kaggle. Set **Accelerator: GPU T4 x2** and turn **Internet** on.
2. Click **Run All**. Loading takes 10–20 minutes. The notebook then prints `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` and `LLM_EXTRA_BODY`.
3. Paste those into `.env`. StudyRAG re-reads them on every question, so it doesn't need a restart.

Limitations: Kaggle gives about 30 GPU-hours a week, interactive sessions stop after about 40 minutes of inactivity, and each session has a new URL and key. Long answers take 1–2 minutes on T4s. Answers stream, so you see text right away and Cloudflare's 100-second limit isn't hit.

## Adding documents

- **In the app**: drag files or a `.zip` onto the sidebar and optionally name a collection. Processing runs in the background with a progress bar. Uploading a file with the same name replaces it.
- **Hundreds of documents**: use [`notebooks/kaggle_ingest.ipynb`](notebooks/kaggle_ingest.ipynb) to OCR and embed everything on Kaggle's GPU. Upload your folders as Kaggle datasets (each top-level folder becomes a collection), run the notebook, and copy `chunks.jsonl`, `embeddings.npy` and `meta.json` into `data/index/`.
  > Kaggle can silently fail to create datasets whose file names contain `&`, `+` or non-ASCII characters. Rename those first.

Supported: `.pdf .docx .pptx .ppt .txt .md .png .jpg .jpeg .webp .bmp .zip` (plus code files). `.ppt` requires LibreOffice (`soffice`) on your PATH.

## Asking questions about images

Click 📎 or paste an image into the message box.

- **Default (any LLM)**: the image is read with OCR, and the extracted text is used to search your notes and is passed to the model. This works well for photos or screenshots of **printed or clearly handwritten questions**.
- **Vision models** (`LLM_VISION=true`, e.g. `gpt-4o-mini`, Ollama `qwen2.5vl`, vLLM `Qwen2.5-VL`): the image itself is also sent to the model. Use this when the question depends on a **diagram, circuit, graph or table**, which OCR can't describe.

## Configuration

Every setting is optional except the LLM ones. See [`.env.example`](.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | Ollama, `qwen3:8b` | The chat model. |
| `LLM_VISION` | `false` | Send attached images to the model. |
| `LLM_EXTRA_BODY` | — | JSON merged into each request. |
| `EMBED_MODEL` | `BAAI/bge-m3` | Multilingual embedding model. Changing it requires re-indexing. |
| `EMBED_DEVICE` | `auto` | `cpu`, `cuda` or `auto`. |
| `TOP_K` | `8` | Passages retrieved per question. |
| `CHUNK_WORDS`, `CHUNK_OVERLAP` | `350`, `50` | Chunk size for new uploads. |
| `OCR_ENABLED`, `OCR_LANGS` | `true`, `en` | EasyOCR, e.g. `en,hi`. |
| `DATA_DIR`, `INDEX_DIR` | `data`, `data/index` | Where documents and the index live. |
| `APP_PASSWORD` | — | Require a password for the UI and API. |
| `HOST`, `PORT` | `0.0.0.0`, `8000` | Server address. |

## Using it from your phone

The server listens on your network, so any device on the same Wi-Fi can open `http://<your-pc-ip>:8000`. To reach it from anywhere, put your PC and phone on [Tailscale](https://tailscale.com) and open `http://<pc-tailscale-ip>:8000`. Set `APP_PASSWORD` if anyone else can reach the address.

## Project layout

```
studyrag/
├── run.py                    # python run.py
├── studyrag/
│   ├── config.py             # settings from .env
│   ├── extract.py            # PDF/Office/image text extraction, OCR, chunking
│   ├── index.py              # on-disk vector index (chunks.jsonl + embeddings.npy)
│   ├── ingest.py             # background upload processing
│   ├── llm.py                # streaming OpenAI-compatible client, prompt
│   └── server.py             # FastAPI: /api/chat (SSE), /api/documents, /api/status
├── web/                      # chat UI (plain HTML/CSS/JS, no build step)
└── notebooks/
    ├── kaggle_ingest.ipynb       # bulk OCR + embedding on Kaggle GPUs
    └── kaggle_llm_server.ipynb   # free Qwen3-32B API on Kaggle
```

### API

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/status` | Model status, OCR availability, index statistics. |
| `GET` | `/api/documents` | Collections, documents and active jobs. |
| `POST` | `/api/documents` | Multipart `files[]` plus `collection`. Returns a job. |
| `GET` | `/api/jobs/{id}` | Progress of an upload job. |
| `DELETE` | `/api/documents?file=...` | Remove a document from the index. |
| `POST` | `/api/chat` | `{question, collection, length, history, image}`. Returns a server-sent event stream of `sources`, `image_text`, `token`, `done` and `error` events. |

## Limitations

- Answer quality depends on your documents. Poor scans and messy handwriting produce noisy OCR text.
- The index is a single NumPy matrix, which works well up to a few hundred thousand chunks.
- No user accounts. `APP_PASSWORD` is a single shared password, intended for personal use.

## License

MIT
