"""Independent parser of Full preparation instructions (text PDFs only)."""
import io
import re
from collections import Counter
from dataclasses import dataclass

import pdfplumber

MAX_BYTES = 15 * 1024 * 1024
MAX_PAGES = 200
MAX_ROWS = 5000
SKU_RE = re.compile(r'[A-Za-z0-9ÑñØø][A-Za-z0-9ÑñØø._/-]*')


@dataclass(frozen=True)
class Item:
    sku: str
    quantity: int
    ml_code: str
    page: int


@dataclass(frozen=True)
class Shipment:
    number: str
    items: tuple
    page_count: int

    @property
    def units(self):
        return sum(item.quantity for item in self.items)


class PDFError(ValueError):
    """A document that cannot be safely converted."""


def parse_pdf(raw):
    if not raw or len(raw) > MAX_BYTES or not raw.startswith(b'%PDF-'):
        raise PDFError('Seleccioná un PDF válido de hasta 15 MB.')
    rows, codes, ids, totals = [], set(), set(), set()
    try:
        with pdfplumber.open(io.BytesIO(raw)) as pdf:
            count = len(pdf.pages)
            if not 1 <= count <= MAX_PAGES:
                raise PDFError('El PDF debe tener entre 1 y 200 páginas.')
            for n, page in enumerate(pdf.pages, 1):
                try:
                    text = page.extract_text() or ''
                    ids.update(re.findall(r'Envío\s*#\s*(\d+)', text, re.I))
                    totals.update((int(a), int(b)) for a, b in re.findall(
                        r'Productos del envío:\s*([0-9]+)\s*\|\s*Total de unidades:\s*([0-9]+)', text, re.I))
                    tables = [t for t in page.extract_tables() if t and t[0] and len(t[0]) >= 2
                              and (t[0][0] or '').strip() == 'PRODUCTO'
                              and (t[0][1] or '').strip() == 'UNIDADES']
                    if len(tables) != 1:
                        raise PDFError(f'Página {n}: no se reconoció una única tabla de productos.')
                    for i, row in enumerate(tables[0][1:], 1):
                        if len(row) < 2:
                            raise PDFError(f'Página {n}, fila {i}: tabla incompleta.')
                        product, qty = (row[0] or ''), (row[1] or '').strip()
                        m = re.search(r'Código\s*ML:\s*(\S+).*?\bSKU:\s*(.*)', product, re.S | re.I)
                        if not m or not re.fullmatch(r'[0-9]+', qty) or not 0 < int(qty) <= 10000000:
                            raise PDFError(f'Página {n}, fila {i}: SKU o cantidad inválidos.')
                        lines = m[2].strip().splitlines()
                        if not lines:
                            raise PDFError(f'Página {n}, fila {i}: SKU vacío.')
                        sku = lines[0].strip()
                        if sku.endswith(('-', '/', '_')):
                            if len(lines) < 3 or not SKU_RE.fullmatch(lines[1].strip()):
                                raise PDFError(f'Página {n}: SKU dividido ambiguo: {sku}.')
                            sku += lines.pop(1).strip()
                        if len(lines) < 2 or not SKU_RE.fullmatch(sku) or len(sku) > 200:
                            raise PDFError(f'Página {n}, fila {i}: SKU no reconocido: {sku!r}.')
                        if m[1] in codes:
                            raise PDFError(f'Código ML repetido: {m[1]}. Revisá el PDF.')
                        codes.add(m[1])
                        rows.append(Item(sku, int(qty), m[1], n))
                        if len(rows) > MAX_ROWS:
                            raise PDFError('El PDF supera las 5000 líneas admitidas.')
                finally:
                    page.close()
    except PDFError:
        raise
    except Exception as exc:
        raise PDFError('No se pudo leer el PDF. Verificá que sea el documento de preparación original, no un escaneo ni un archivo protegido.') from exc
    if len(ids) != 1 or len(totals) != 1 or not rows:
        raise PDFError('Número de envío, productos o totales de cabecera ausentes o ambiguos.')
    number = next(iter(ids))
    if len(number) > 32:
        raise PDFError('Número de envío inválido.')
    expected = next(iter(totals))
    actual = (len(rows), sum(item.quantity for item in rows))
    if expected != actual:
        raise PDFError(f'Totales no coinciden. PDF: {expected[0]} productos / {expected[1]} unidades. Lectura: {actual[0]} / {actual[1]}.')
    duplicates = [sku for sku, c in Counter(item.sku for item in rows).items() if c > 1]
    if duplicates:
        raise PDFError('SKU repetidos; revisar antes de importar: ' + ', '.join(duplicates))
    return Shipment(number, tuple(rows), count)
