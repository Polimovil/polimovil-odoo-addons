import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

MODULE = Path(__file__).resolve().parents[1] / 'polimovil_full_importer/services/pdf_reader.py'
spec = importlib.util.spec_from_file_location('full_pdf_reader', MODULE)
reader = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = reader
spec.loader.exec_module(reader)


def simulated_pdf(rows, totals='2 | Total de unidades: 10', number='123456'):
    page = MagicMock()
    page.extract_text.return_value = f'Envío #{number}\nProductos del envío: {totals}'
    page.extract_tables.return_value = [[['PRODUCTO', 'UNIDADES']] + rows]
    pdf = MagicMock()
    pdf.__enter__.return_value.pages = [page]
    return pdf


class ReaderTest(unittest.TestCase):
    def test_wrapped_sku(self):
        rows = [['Código ML: ML1 Código universal: N/A SKU: KIT-\nD10K\nProducto A', '2'],
                ['Código ML: ML2 Código universal: N/A SKU: 5XPD-50-PU-3/8\nProducto B', '8']]
        with patch.object(reader.pdfplumber, 'open', return_value=simulated_pdf(rows)):
            result = reader.parse_pdf(b'%PDF-1.7')
        self.assertEqual(result.number, '123456')
        self.assertEqual(result.units, 10)
        self.assertEqual([i.sku for i in result.items], ['KIT-D10K', '5XPD-50-PU-3/8'])

    def test_wrong_totals(self):
        rows = [['Código ML: ML1 SKU: A\nProducto A', '2']]
        with patch.object(reader.pdfplumber, 'open', return_value=simulated_pdf(rows)):
            with self.assertRaisesRegex(reader.PDFError, 'Totales no coinciden'):
                reader.parse_pdf(b'%PDF-1.7')

    def test_duplicate_sku(self):
        rows = [['Código ML: ML1 SKU: A\nProducto A', '2'], ['Código ML: ML2 SKU: A\nProducto B', '8']]
        with patch.object(reader.pdfplumber, 'open', return_value=simulated_pdf(rows)):
            with self.assertRaisesRegex(reader.PDFError, 'SKU repetidos'):
                reader.parse_pdf(b'%PDF-1.7')

    def test_duplicate_ml_code(self):
        rows = [['Código ML: ML1 SKU: A\nProducto A', '2'], ['Código ML: ML1 SKU: B\nProducto B', '8']]
        with patch.object(reader.pdfplumber, 'open', return_value=simulated_pdf(rows)):
            with self.assertRaisesRegex(reader.PDFError, 'Código ML repetido'):
                reader.parse_pdf(b'%PDF-1.7')

    def test_invalid_quantity(self):
        rows = [['Código ML: ML1 SKU: A\nProducto A', '0']]
        with patch.object(reader.pdfplumber, 'open', return_value=simulated_pdf(rows)):
            with self.assertRaisesRegex(reader.PDFError, 'cantidad inválidos'):
                reader.parse_pdf(b'%PDF-1.7')

    def test_not_pdf(self):
        with self.assertRaises(reader.PDFError):
            reader.parse_pdf(b'not a pdf')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1].endswith('.pdf'):
        result = reader.parse_pdf(Path(sys.argv[1]).read_bytes())
        print(f'Envío {result.number}: {len(result.items)} SKU, {result.units} unidades, {result.page_count} páginas')
        for item in result.items:
            print(item.sku, item.quantity, sep='\t')
    else:
        unittest.main()
