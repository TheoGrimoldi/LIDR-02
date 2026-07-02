"""
Genera PDFs sintéticos de tamaños calibrados (por longitud de texto extraíble).

Los PDFs NO se comitean: el runner los regenera (son determinísticos). Los "KB"
se refieren a la longitud del texto (lo que realmente estresa al CAG: el texto
extraído entra al prompt), no al tamaño exacto del archivo. (Documentado en REPORT.)

Cada PDF incluye un MARKER reconocible para medir el recall del contenido del
adjunto en la respuesta del modelo.
"""

from pathlib import Path

from fpdf import FPDF

LOREM = (
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod "
    "tempor incididunt ut labore et dolore magna aliqua. "
)

# Requisito distintivo embebido en el adjunto: medimos si la estimación lo refleja.
ATTACH_REQUIREMENT = "REQUISITO CLAVE: el sistema debe soportar 10000 usuarios concurrentes con alta disponibilidad."
ATTACH_KEYWORD = "10000"

FIXTURES_DIR = Path(__file__).parent
SIZES_CHARS = {5: 5000, 20: 20000, 50: 50000, 100: 100000}


def _make_text(target_chars: int) -> str:
    body = (LOREM * ((target_chars // len(LOREM)) + 1))[:target_chars]
    return f"{ATTACH_REQUIREMENT} {body}"


def build_pdf(target_chars: int, path: Path) -> Path:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, _make_text(target_chars))
    pdf.output(str(path))
    return path


def build_all() -> dict[int, Path]:
    """Genera attach_{5,20,50,100}kb.pdf y devuelve {kb: path}."""
    paths = {}
    for kb, chars in SIZES_CHARS.items():
        path = FIXTURES_DIR / f"attach_{kb}kb.pdf"
        build_pdf(chars, path)
        paths[kb] = path
    return paths


if __name__ == "__main__":
    for kb, path in build_all().items():
        print(f"{kb}KB -> {path.name} ({path.stat().st_size} bytes)")
