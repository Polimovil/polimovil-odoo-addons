from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockLocation(models.Model):
    _inherit = "stock.location"

    removal_priority = fields.Integer(
        string="Prioridad de extracción",
        default=5,
        required=True,
        help="De 1 (primera opción) a 10 (última opción). "
             "Solo se utiliza al seleccionar la estrategia 'Prioridad por ubicación'.",
    )

    @api.constrains("removal_priority")
    def _check_removal_priority(self):
        for location in self:
            if not 1 <= location.removal_priority <= 10:
                raise ValidationError(
                    _("La prioridad de extracción debe estar entre 1 y 10.")
                )
