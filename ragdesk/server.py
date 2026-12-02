"""FastAPI app: chat (streamed), document library, uploads. Serves the web UI from /web."""
import base64
import io
import json
import secrets
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__
from .config import ROOT, settings
from .extract import ocr_available, ocr_image
from .index import embed, index
from .ingest import jobs, save_uploads, start_job
from .llm import build_messages, ping, stream_chat

app = FastAPI(title="Ragdesk", version=__version__)
WEB = ROOT / "web"
MAX_UPLOAD_MB = 200


def auth(x_app_password: Optional[str] = Header(default=None)):
    if settings.app_password and not secrets.compare_digest(x_app_password or "", settings.app_password):
        raise HTTPException(401, "password required")


# ---------------------------------------------------------------- status
@app.get("/api/status")
def status(_=Depends(auth)):
    ok, err = ping()
    return {"version": __version__,
            "llm": {"model": settings.llm_model, "online": ok, "error": err, "vision": settings.llm_vision},
            "ocr": ocr_available(), "app": {"name": settings.app_name, "tagline": settings.app_tagline}, "index": index.stats(), "password": bool(settings.app_password)}


@app.get("/api/auth")
def auth_check(_=Depends(auth)):
    return {"ok": True}


# ---------------------------------------------------------------- library
@app.get("/api/documents")
def documents(_=Depends(auth)):
    return {"collections": index.collections(), "documents": index.documents(),
            "jobs": [j for j in jobs.values() if j["status"] != "done" or j.get("errors")][-5:]}


@app.post("/api/documents")
async def upload(files: List[UploadFile] = File(...), collection: str = Form("General"), _=Depends(auth)):
    payload, total = [], 0
    for f in files:
        data = await f.read()
        total += len(data)
        if total > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"upload larger than {MAX_UPLOAD_MB} MB; split it or use the Kaggle notebook")
        payload.append((f.filename, data))
    collection, paths = save_uploads(payload, collection)
    if not paths:
        raise HTTPException(400, "no supported files (pdf, docx, pptx, ppt, txt, md, images, zip)")
    return start_job(collection, paths)


@app.get("/api/jobs/{jid}")
def job(jid: str, _=Depends(auth)):
    if jid not in jobs:
        raise HTTPException(404)
    return jobs[jid]


@app.delete("/api/documents")
def delete(file: str = Query(...), _=Depends(auth)):
    removed = index.remove_file(file)
    p = (settings.docs_dir / file).resolve()
    if p.is_file() and settings.docs_dir.resolve() in p.parents:
        p.unlink()
    return {"removed_chunks": removed}


# ---------------------------------------------------------------- chat
class Turn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = ""
    collection: str = "All"
    length: str = "medium"
    history: List[Turn] = []
    image: Optional[str] = None      # data URL (data:image/png;base64,...)


def _sse(obj):
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
def chat(req: ChatRequest, _=Depends(auth)):
    def gen():
        image_text = ""
        if req.image:
            try:
                from PIL import Image
                raw = base64.b64decode(req.image.split(",", 1)[-1])
                image_text = ocr_image(Image.open(io.BytesIO(raw)))
                yield _sse({"type": "image_text", "text": image_text,
                            "note": None if image_text or settings.llm_vision else "no text could be read from the image"})
            except Exception as e:
                yield _sse({"type": "image_text", "text": "", "note": f"could not read image: {e}"})
        query = " ".join(x for x in (req.question.strip(), image_text) if x)
        if not query:
            yield _sse({"type": "error", "message": "Type a question or attach an image with readable text."})
            return
        hits = index.search(embed([query])[0], settings.top_k, req.collection) if index.chunks else []
        yield _sse({"type": "sources", "sources": [
            {"n": i + 1, "collection": c["collection"], "folder": c.get("folder", ""), "file": c["file"],
             "name": Path(c["file"]).name, "page": c.get("page", 1), "method": c.get("method", "text"),
             "score": round(s, 3), "text": c["text"][:700]} for i, (c, s) in enumerate(hits)]})
        msgs = build_messages(req.question, hits, req.length, [t.model_dump() for t in req.history],
                              req.image, image_text)
        try:
            for delta in stream_chat(msgs):
                yield _sse({"type": "token", "text": delta})
            yield _sse({"type": "done"})
        except Exception as e:
            yield _sse({"type": "error", "message": f"LLM not reachable: {e}"})

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------------------------------------------------------------- web UI
@app.get("/")
def home():
    return FileResponse(WEB / "index.html")


app.mount("/", StaticFiles(directory=WEB), name="web")


def main():
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
