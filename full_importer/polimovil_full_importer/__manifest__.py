{
    'name': 'POLIMOVIL - Importador Full',
    'summary': 'Crear traslados internos desde PDF de Mercado Libre Full',
    'version': '19.0.1.0.1',
    'category': 'Inventory/Inventory',
    'author': 'POLIMOVIL RUEDAS',
    'license': 'LGPL-3',
    'depends': ['stock', 'mrp'],
    'external_dependencies': {'python': ['pdfplumber']},
    'data': [
        'security/ir.model.access.csv',
        'views/stock_picking_views.xml',
        'views/full_import_wizard_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
