"""Prueba del lector del BNA (no necesita Odoo): python -m unittest discover -s tests -p 'test_bna_parser.py'"""
import importlib.util
import os
import unittest
from datetime import date

AQUI = os.path.dirname(__file__)
spec = importlib.util.spec_from_file_location("bna_parser", os.path.join(AQUI, "..", "models", "bna_parser.py"))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)


class TestParser(unittest.TestCase):
    def _html(self):
        return open(os.path.join(AQUI, "bna_fixture.html"), "rb").read()

    def test_billetes_venta(self):
        fecha, cot = bp.parse_billetes(self._html())
        self.assertEqual(fecha, date(2026, 12, 17))
        self.assertEqual(cot["USD"], (1595.0, 1645.0))   # billetes, NO divisas (1619)
        self.assertEqual(cot["EUR"][1], 1810.0)
        self.assertAlmostEqual(cot["BRL"][1], 295.0)      # el real viene cada 100 unidades

    def test_numeros(self):
        self.assertEqual(bp._num("1.645,50"), 1645.5)
        self.assertEqual(bp._num("1610.0000"), 1610.0)

    def test_formato_roto(self):
        with self.assertRaises(ValueError):
            bp.parse_billetes(b"<html><body><p>mantenimiento</p></body></html>")
        with self.assertRaises(ValueError):
            bp.parse_billetes(self._html().replace(b"1645,00", b"15,00"))   # venta < compra
