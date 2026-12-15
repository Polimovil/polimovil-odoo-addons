from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockLot(models.Model):
    _inherit = "stock.lot"

    lot_removal_priority = fields.Integer(
        string="Prioridad de extracción del lote",
        default=5,
        required=True,
        help=(
            "De 1 (primera opción) a 10 (última opción). "
            "Tiene preferencia sobre la prioridad de la estantería "
            "cuando se usa 'Prioridad por ubicación' en la extracción."
        ),
    )

    @api.constrains("lot_removal_priority")
    def _check_lot_removal_priority(self):
        for lot in self:
            if not 1 <= lot.lot_removal_priority <= 10:
                raise ValidationError(
                    _("La prioridad de extracción del lote debe estar entre 1 y 10.")
                )
