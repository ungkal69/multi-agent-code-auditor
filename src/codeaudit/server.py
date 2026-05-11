"""FastAPI application exposing the multi-agent pipeline over HTTP."""

from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from codeaudit import __version__
from codeaudit.models import AuditReport
from codeaudit.orchestrator import Orchestrator

_REPO_ROOT = Path(__file__).resolve().parents[2]
_FRONTEND_DIR = _REPO_ROOT / "frontend"

app = FastAPI(title="CodeAudit-MA", version=__version__)


class SnippetRequest(BaseModel):
    code: str
    filename: str = "snippet.py"


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/api/audit/snippet", response_model=AuditReport)
def audit_snippet(req: SnippetRequest) -> AuditReport:
    if not req.code.strip():
        raise HTTPException(status_code=400, detail="`code` must not be empty.")
    with tempfile.TemporaryDirectory(prefix="codeaudit-") as tmp:
        path = Path(tmp) / req.filename
        path.write_text(req.code, encoding="utf-8")
        return Orchestrator().run(path)


@app.post("/api/audit/upload", response_model=AuditReport)
async def audit_upload(file: UploadFile) -> AuditReport:
    name = file.filename or "upload"
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    with tempfile.TemporaryDirectory(prefix="codeaudit-") as tmp:
        tmp_path = Path(tmp)
        if name.endswith(".zip"):
            archive = tmp_path / "upload.zip"
            archive.write_bytes(data)
            try:
                with zipfile.ZipFile(archive) as zf:
                    zf.extractall(tmp_path / "src")
            except zipfile.BadZipFile as exc:
                raise HTTPException(status_code=400, detail=f"Bad zip: {exc}") from exc
            target = tmp_path / "src"
        elif name.endswith(".py"):
            target = tmp_path / name
            target.write_bytes(data)
        else:
            raise HTTPException(status_code=400, detail="Only .py or .zip files are supported.")
        return Orchestrator().run(target)


if _FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_FRONTEND_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(_FRONTEND_DIR / "index.html")
