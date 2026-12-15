from odoo import api, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    @api.model
    def _get_removal_strategy_order(self, removal_strategy):
        if removal_strategy == "location_priority":
            # Stable FIFO base order; the additional priorities apply below.
            return "in_date ASC, id ASC"
        return super()._get_removal_strategy_order(removal_strategy)

    def _gather(self, product_id, location_id, lot_id=None, package_id=None,
                owner_id=None, strict=False, qty=0):
        quants = super()._gather(
            product_id, location_id, lot_id=lot_id, package_id=package_id,
            owner_id=owner_id, strict=strict, qty=qty,
        )
        if (strict or self._get_removal_strategy(product_id, location_id) != "location_priority"):
            # Exact-location/lot updates must keep Odoo's own quant ordering.
            return quants

        # Preserve the standard lot-before-untracked rule. Among tracked
        # quants, prioritize the lot first, then the physical shelf.
        # FIFO and quant ID break any remaining ties.
        return quants.sorted(
            key=lambda quant: (
                not bool(quant.lot_id),
                quant.lot_id.lot_removal_priority if quant.lot_id else 5,
                quant.location_id.removal_priority,
                quant.in_date,
                quant.id,
            )
        )
