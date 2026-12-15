from odoo import fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    polimovil_full_number = fields.Char(
        string='Número de envío Full', readonly=True, copy=False, index=True,
        help='Identificador del documento de preparación de Mercado Libre Full.',
    )
    _polimovil_full_number_unique = models.Constraint(
        'UNIQUE(company_id, polimovil_full_number)',
        'Ya existe un traslado para este envío Full en la compañía.',
    )
