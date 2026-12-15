{
    "name": "Prioridad de extracción por ubicación y lote",
    "version": "19.0.1.3.0",
    "summary": "Prioridades de extracción de 1 a 10, primero por lote y luego por ubicación",
    "category": "Inventory/Inventory",
    "author": "Polimovil Ruedas",
    "license": "LGPL-3",
    "depends": ["stock"],
    "data": [
        "data/removal_strategy.xml",
        "views/stock_location_views.xml",
        "views/stock_lot_views.xml",
    ],
    "installable": True,
    "application": False,
}
