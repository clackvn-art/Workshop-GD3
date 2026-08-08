import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from ai_engine import stream_chat
from rag_engine import ensure_indexed, index_pdf

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="Build Your Own AI Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PageContext(BaseModel):
    url: str = ""
    title: str = ""


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None
    page_context: PageContext | None = None


@app.on_event("startup")
def startup() -> None:
    # Automatically index the sample PDF on first startup.
    ensure_indexed()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/rag/index")
def rag_index():
    count = index_pdf()
    return {"status": "ok", "chunks": count}


@app.post("/api/chat")
def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())
    page_context = (
        request.page_context.model_dump()
        if request.page_context
        else {}
    )

    def event_stream():
        yield f"data: {json.dumps({'type': 'session', 'session_id': session_id}, ensure_ascii=False)}\n\n"

        try:
            for event_type, content in stream_chat(
                session_id,
                request.message,
                page_context,
            ):
                payload = {
                    "type": event_type,
                    "content": content,
                }
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            yield "data: [DONE]\n\n"
        except Exception as exc:
            payload = {
                "type": "error",
                "content": str(exc),
            }
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/")
def frontend():
    return FileResponse(BASE_DIR / "frontend" / "index.html")


@app.get("/frontend/{filename}")
def frontend_file(filename: str):
    return FileResponse(BASE_DIR / "frontend" / filename)


@app.get("/embed-widget/widget.js")
def widget_js():
    return FileResponse(BASE_DIR / "embed-widget" / "widget.js", media_type="application/javascript")
