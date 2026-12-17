"""Pruebas dentro de Odoo (sin internet: se reemplaza la descarga). NO se pudieron ejecutar al escribirlas: correrlas en la rama test."""
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

MOD = "odoo.addons.polimovil_currency_bna.models.res_company"


def _pagina(fecha="17/12/2026", venta="1645,00"):
    return (
        '<div id="billetes"><table class="table cotizacion"><thead><tr><th class="fechaCot">%s</th><th>Compra</th><th>Venta</th></tr></thead>'
        '<tbody><tr><td class="tit">Dolar U.S.A</td><td>1595,00</td><td>%s</td></tr></tbody></table></div>' % (fecha, venta)
    ).encode()


class _Resp:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass


@tagged("post_install", "-at_install")
class TestBnaCompany(TransactionCase):
    def setUp(self):
        super().setUp()
        self.company = self.env.company
        self.monedas = self.env["res.currency"].with_context(active_test=False).search([("name", "in", ["ARS", "USD"])])
        self.hoy = self.company._bna_hoy()

    def _parse(self, contenido):
        with patch(MOD + ".requests.get", return_value=_Resp(contenido)), patch.object(type(self.company), "_bna_avisar", lambda *a: None):
            return self.company._parse_bna_data(self.monedas)

    def test_primera_carga_se_acepta(self):
        usd = self.monedas.filtered(lambda c: c.name == "USD")
        self.env["res.currency.rate"].create({"currency_id": usd.id, "name": self.hoy - timedelta(days=1), "company_id": self.company.id, "inverse_company_rate": 1000.0})
        self.company.bna_last_sync = False
        res = self._parse(_pagina(fecha=self.hoy.strftime("%-d/%-m/%Y")))
        self.assertTrue(res)  # la tasa previa (1000) es muy distinta, pero es la primera carga de BNA
        self.assertTrue(self.company.bna_last_sync)
        self.assertFalse(self.company.bna_last_error)

    def test_proteccion_desde_la_segunda_carga(self):
        usd = self.monedas.filtered(lambda c: c.name == "USD")
        self.env["res.currency.rate"].create({"currency_id": usd.id, "name": self.hoy - timedelta(days=1), "company_id": self.company.id, "inverse_company_rate": 1000.0})
        self.company.bna_last_sync = fields.Datetime.now()
        self.assertFalse(self._parse(_pagina(fecha=self.hoy.strftime("%-d/%-m/%Y"))))
        self.assertIn("variación", self.company.bna_last_error)

    def test_fecha_futura_se_rechaza(self):
        manana = self.hoy + timedelta(days=1)
        self.assertFalse(self._parse(_pagina(fecha=manana.strftime("%-d/%-m/%Y"))))
        self.assertTrue(self.company.bna_last_error)

    def test_pagina_rota_deja_el_error_visible(self):
        self.assertFalse(self._parse(b"<html><body>mantenimiento</body></html>"))
        self.assertTrue(self.company.bna_last_error)
        self.assertEqual(self.company.bna_error_count, 1)
