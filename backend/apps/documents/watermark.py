"""Per-user dynamic PDF watermark - deters leaks of board papers (A.5.14 information transfer)."""
import io
import secrets

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import Color
from reportlab.pdfgen import canvas


def _stamp(width: float, height: float, text: str) -> PdfReader:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    c.setFillColor(Color(0.82, 0.12, 0.24, alpha=0.12))
    c.setFont("Helvetica-Bold", 28)
    c.saveState()
    c.translate(width / 2, height / 2)
    c.rotate(35)
    c.drawCentredString(0, 0, text)
    c.restoreState()
    c.setFillColor(Color(0.3, 0.3, 0.3, alpha=0.6))
    c.setFont("Helvetica", 7)
    c.drawString(24, 14, text)
    c.save()
    buf.seek(0)
    return PdfReader(buf)


def watermark_pdf(data: bytes, text: str) -> bytes:
    reader = PdfReader(io.BytesIO(data))
    writer = PdfWriter()
    for page in reader.pages:
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        page.merge_page(_stamp(w, h, text).pages[0])
        writer.add_page(page)
    # Opens without a password; random owner password blocks edit/copy, allows print.
    writer.encrypt(user_password="", owner_password=secrets.token_hex(16), permissions_flag=0b0100)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
