"""Background ingestion jobs: uploaded files -> pages -> chunks -> vectors -> index."""
import threading
import time
import uuid
import zipfile
from pathlib import Path

from .config import settings
from .extract import SUPPORTED, chunk_text, extract
from .index import embed, index

jobs = {}
_queue_lock = threading.Lock()   # one ingest at a time (OCR + embedding are heavy)


def _safe_name(name):
    keep = "".join(ch if ch.isalnum() or ch in " ._-()" else "_" for ch in name).strip()
    return keep or "file"


def save_uploads(files, collection):
    """files: list of (filename, bytes). Zips are expanded, keeping their folder structure."""
    collection = _safe_name(collection or "General")
    root = settings.docs_dir / collection
    saved = []
    for name, data in files:
        name = Path(name).name
        if name.lower().endswith(".zip"):
            tmp = root / ("_upload_" + uuid.uuid4().hex + ".zip")
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(data)
            with zipfile.ZipFile(tmp) as zf:
                for m in zf.infolist():
                    if m.is_dir() or "__MACOSX" in m.filename:
                        continue
                    parts = [_safe_name(p) for p in Path(m.filename).parts if p not in ("..", "")]
                    if not parts or Path(parts[-1]).suffix.lower() not in SUPPORTED:
                        continue
                    dest = root.joinpath(*parts)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(zf.read(m))
                    saved.append(dest)
            tmp.unlink()
        elif Path(name).suffix.lower() in SUPPORTED:
            dest = root / _safe_name(name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            saved.append(dest)
    return collection, saved


def start_job(collection, paths):
    jid = uuid.uuid4().hex[:12]
    jobs[jid] = {"id": jid, "collection": collection, "total": len(paths), "done": 0,
                 "current": "", "status": "queued", "added_chunks": 0, "errors": [], "started": time.time()}
    threading.Thread(target=_run, args=(jid, collection, paths), daemon=True).start()
    return jobs[jid]


def _run(jid, collection, paths):
    job = jobs[jid]
    with _queue_lock:
        job["status"] = "running"
        for p in paths:
            rel = p.relative_to(settings.docs_dir).as_posix()      # collection/.../file
            parts = Path(rel).parts
            folder = parts[1] if len(parts) > 2 else ""
            job["current"] = p.name
            try:
                recs = []
                for page, text, method in extract(p):
                    for j, c in enumerate(chunk_text(text)):
                        recs.append({"id": f"{rel}#p{page}#c{j}", "collection": collection, "folder": folder,
                                     "file": rel, "page": page, "method": method, "text": c})
                if recs:
                    vecs = embed([r["text"] for r in recs])
                    index.remove_file(rel)          # re-upload replaces the old version
                    index.add(recs, vecs)
                    job["added_chunks"] += len(recs)
                else:
                    job["errors"].append({"file": p.name, "error": "no text found"})
            except Exception as e:  # keep going on bad files
                job["errors"].append({"file": p.name, "error": f"{type(e).__name__}: {e}"})
            job["done"] += 1
        job["status"] = "done"
        job["current"] = ""
