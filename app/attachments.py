"""
Extracción de texto de adjuntos — Camino B (extracción local).

Elegimos extraer el texto en el servicio (con pypdf / python-docx) en vez de
subir los archivos al LLM multimodal (Camino A). Motivos:
- Independiente del proveedor (no acopla al LLM multimodal).
- Más control sobre qué texto entra al prompt.
- Prepara el terreno para el chunking de RAG en el módulo 3.

Trabaja sobre bytes (no sobre UploadFile) para que sea fácil de testear.
"""

import io

from docx import Document
from pypdf import PdfReader


def _extract_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _extract_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs)


def extract_text(filename: str, data: bytes) -> str:
    """Extrae texto según la extensión del archivo. Tipo no soportado -> ''."""
    name = filename.lower()
    if name.endswith(".pdf"):
        return _extract_pdf(data)
    if name.endswith(".docx"):
        return _extract_docx(data)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    return ""


def build_attachments_block(items: list[tuple[str, bytes]]) -> str:
    """
    Concatena el texto de varios adjuntos con un separador claro por archivo:
        --- attachment: filename.pdf ---
    `items` es una lista de (filename, data_bytes).
    """
    blocks = []
    for filename, data in items:
        text = extract_text(filename, data).strip()
        if text:
            blocks.append(f"--- attachment: {filename} ---\n{text}")
    return "\n\n".join(blocks)
