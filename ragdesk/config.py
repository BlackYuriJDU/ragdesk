"""Settings, read from environment variables or a .env file in the project root."""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _path(name, default):
    p = Path(os.getenv(name, default)).expanduser()
    return p if p.is_absolute() else (ROOT / p)


class Settings:
    def reload(self):
        load_dotenv(ROOT / ".env", override=True)
        # --- LLM: any OpenAI-compatible chat endpoint (vLLM on Kaggle, Ollama, LM Studio, OpenAI, ...)
        self.llm_base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.llm_model = os.getenv("LLM_MODEL", "qwen3:8b")
        self.llm_vision = _bool("LLM_VISION", False)          # model accepts images
        self.llm_max_tokens = int(os.getenv("LLM_MAX_TOKENS", "1500"))
        self.llm_temperature = float(os.getenv("LLM_TEMPERATURE", "0.3"))
        try:
            self.llm_extra_body = json.loads(os.getenv("LLM_EXTRA_BODY", "{}") or "{}")
        except json.JSONDecodeError:
            self.llm_extra_body = {}
        # --- Retrieval
        self.embed_model = os.getenv("EMBED_MODEL", "BAAI/bge-m3")
        self.embed_device = os.getenv("EMBED_DEVICE", "auto")  # auto | cpu | cuda
        self.top_k = int(os.getenv("TOP_K", "8"))
        self.chunk_words = int(os.getenv("CHUNK_WORDS", "350"))
        self.chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "50"))
        # --- Storage
        self.data_dir = _path("DATA_DIR", "data")
        self.index_dir = _path("INDEX_DIR", str(self.data_dir / "index"))
        self.docs_dir = self.data_dir / "documents"
        # --- OCR (scanned PDFs, photos, image questions)
        self.ocr_enabled = _bool("OCR_ENABLED", True)
        self.ocr_langs = [s.strip() for s in os.getenv("OCR_LANGS", "en").split(",") if s.strip()]
        # --- Server
        self.host = os.getenv("HOST", "0.0.0.0")
        self.port = int(os.getenv("PORT", "8000"))
        self.app_password = os.getenv("APP_PASSWORD", "")      # optional shared password for the UI/API
        # --- Branding / behaviour
        self.app_name = os.getenv("APP_NAME", "Ragdesk")
        self.app_tagline = os.getenv("APP_TAGLINE", "Chat with your documents")
        self.system_prompt = os.getenv("SYSTEM_PROMPT", "")    # extra instructions: role, tone, language, format
        for d in (self.index_dir, self.docs_dir):
            d.mkdir(parents=True, exist_ok=True)
        return self


settings = Settings().reload()
