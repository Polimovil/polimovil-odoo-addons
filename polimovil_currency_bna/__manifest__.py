{
    "name": "POLIMOVIL - Cotizacion BNA",
    "version": "19.0.1.0.3",
    "category": "Localization/Argentina",
    "summary": "Agrega 'Banco de la Nación Argentina (billetes, venta)' como servicio de actualización automática de monedas",
    "description": """
Agrega un servicio de cotización a Contabilidad > Ajustes > Monedas > Servicio:
"Banco de la Nación Argentina (billetes, venta)". Toma la cotización de VENTA de la pestaña
"Cotización Billetes" de https://www.bna.com.ar/Personas (dólar, euro y real).

- Odoo la actualiza una vez por día con su proceso normal ("Currency: rate update").
- Además, este módulo la refresca cada hora en días hábiles entre las 10 y las 18 hs (Buenos Aires),
  para que la cotización del día quede igual a la que muestra el banco.
- Si el banco cambia el formato de la página o el valor es sospechoso, NO se carga nada: el motivo queda visible en Ajustes
  (debajo del servicio) y se avisa por OdooBot a los administradores de contabilidad (tras 3 fallos seguidos, o enseguida si el valor es raro).
- La protección de variación (25 %) rige desde la segunda carga correcta; la primera se acepta.
- En Ajustes hay un botón propio para actualizar al instante y ver el resultado o el error.
- IMPORTANTE: el intervalo debe quedar en 'Diario' (l10n_ar_currency_update ignora 'Manual').
- No modifica ni desinstala la actualización por ARCA: para volver, se elige "ARCA Web Service" en Ajustes.
""",
    "author": "POLIMOVIL RUEDAS",
    "license": "LGPL-3",
    "depends": ["currency_rate_live", "l10n_ar_currency_update"],
    "data": ["data/ir_cron_data.xml", "views/res_config_settings_views.xml"],
    "installable": True,
    "application": False,
}
