"""Lectura de la página del BNA. Sin dependencias de Odoo (se puede probar sola)."""
import re
from datetime import datetime

from lxml import html as lxml_html

# Nombre que muestra el banco -> (código de moneda, unidades por cotización)
BNA_NAMES = {
    "dolar u.s.a": ("USD", 1),
    "dolar usa": ("USD", 1),
    "euro": ("EUR", 1),
    "real": ("BRL", 100),  # el banco cotiza el real cada 100 unidades (lleva asterisco)
}


def _num(text):
    """'1645,00' -> 1645.0 ; '1.645,50' -> 1645.5 ; '1610.0000' -> 1610.0"""
    t = (text or "").strip().replace("$", "").replace(" ", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def _norm(name):
    return re.sub(r"[\s*]+", " ", (name or "").lower().replace("*", " ")).strip()


def parse_billetes(content):
    """Devuelve (fecha, {codigo: (compra, venta)}) de la tabla 'Cotización Billetes', con valores por 1 unidad.
    Levanta ValueError si la página no tiene el formato esperado."""
    doc = lxml_html.fromstring(content)
    tablas = doc.xpath('//div[@id="billetes"]//table[contains(@class, "cotizacion")]')
    if not tablas:
        raise ValueError("No encontré la tabla de billetes (div#billetes) en la página del BNA")
    tabla = tablas[0]
    th = tabla.xpath('.//th[contains(@class, "fechaCot")]')
    if not th:
        raise ValueError("No encontré la fecha de la cotización")
    fecha = datetime.strptime(th[0].text_content().strip(), "%d/%m/%Y").date()
    res = {}
    for tr in tabla.xpath(".//tbody/tr"):
        tds = [td.text_content().strip() for td in tr.xpath("./td")]
        if len(tds) < 3:
            continue
        clave = BNA_NAMES.get(_norm(tds[0]))
        if not clave:
            continue
        codigo, unidades = clave
        compra, venta = _num(tds[1]) / unidades, _num(tds[2]) / unidades
        if not (0 < compra <= venta * 1.5 and venta > 0):
            raise ValueError("Valores raros para %s: compra=%s venta=%s" % (codigo, tds[1], tds[2]))
        res[codigo] = (compra, venta)
    if not res:
        raise ValueError("La tabla del BNA no trae ninguna moneda conocida")
    return fecha, res
