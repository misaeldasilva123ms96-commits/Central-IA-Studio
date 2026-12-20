import io
from pathlib import Path

import pytest
from pypdf import PdfWriter

from backend.attachments import extract_isolated


def test_private_worker_large_png_and_blank_pdf():
    original = (Path(__file__).resolve().parents[1]/'frontend/public/central-mark.png').read_bytes()
    assert len(original) > 256 * 1024
    result = extract_isolated('imagem ação.png', original)
    assert result['data'] == original
    assert result['vision'].startswith(b'\xff\xd8')
    assert result['name'] == 'imagem ação.png'
    pdf = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=120, height=120)
    writer.write(pdf)
    result = extract_isolated('página.pdf', pdf.getvalue())
    assert result['data'] == pdf.getvalue()
    assert 'PDF sem texto' in result['warning']
    with pytest.raises(ValueError):
        extract_isolated('foto.png', b'invalid')
