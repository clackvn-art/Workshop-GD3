import os
from pathlib import Path
from typing import List

import chromadb
from pypdf import PdfReader
from chromadb.utils import embedding_functions


BASE_DIR = Path(__file__).resolve().parent.parent
PDF_PATH = BASE_DIR / "data" / "company_policy.pdf"
CHROMA_PATH = BASE_DIR / "chroma_db"

# Chroma's local default embedding function keeps the workshop self-contained.
embedding_function = embedding_functions.DefaultEmbeddingFunction()

client = chromadb.PersistentClient(path=str(CHROMA_PATH))
collection = client.get_or_create_collection(
    name="company_policy",
    embedding_function=embedding_function,
)


def load_pdf(pdf_path: str | Path = PDF_PATH) -> str:
    reader = PdfReader(str(pdf_path))
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    return "\n".join(pages)


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> List[str]:
    if overlap >= chunk_size:
        raise ValueError("overlap phải nhỏ hơn chunk_size")

    chunks = []
    start = 0
    step = chunk_size - overlap

    while start < len(text):
        chunk = text[start:start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        start += step

    return chunks


def index_pdf() -> int:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy PDF: {PDF_PATH}")

    text = load_pdf(PDF_PATH)
    chunks = chunk_text(text)

    if not chunks:
        raise ValueError("PDF không có nội dung văn bản để index.")

    ids = [f"chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {"source": PDF_PATH.name, "chunk": i}
        for i in range(len(chunks))
    ]

    collection.upsert(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
    )
    return len(chunks)


def retrieve_context(query: str, top_k: int = 3) -> List[str]:
    if not query.strip():
        return []

    # If the collection is empty, return no context.
    if collection.count() == 0:
        return []

    result = collection.query(
        query_texts=[query],
        n_results=min(top_k, collection.count()),
    )
    return result.get("documents", [[]])[0]


def ensure_indexed() -> None:
    if collection.count() == 0 and PDF_PATH.exists():
        index_pdf()
