{
    'name': 'POLIMOVIL - Búsqueda de productos por secuencia',
    'version': '19.0.1.1.0',
    'summary': 'Ordena productos por secuencia (listas, kanban y buscador de líneas) '
               'y pone primero la coincidencia exacta de Referencia interna. '
               'Ordena también los conteos físicos en Código de barras.',
    'author': 'POLIMOVIL RUEDAS',
    'category': 'Inventory/Products',
    'license': 'LGPL-3',
    'depends': ['product', 'stock_barcode'],
    'assets': {
        'web.assets_backend': [
            'polimovil_product_sequence_search/static/src/js/barcode_quant_sequence.js',
        ],
    },
    'data': [],
    'installable': True,
    'application': False,
}
