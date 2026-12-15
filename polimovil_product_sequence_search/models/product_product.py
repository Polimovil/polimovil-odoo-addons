from odoo import api, models
from odoo.fields import Domain

from ._exact import POSITIVE_OPERATORS, escape_like, merge_exact_first


class ProductProduct(models.Model):
    _inherit = 'product.product'

    # Original Odoo 19: "default_code, name, id"
    # "sequence" es el campo de la plantilla (heredado vía _inherits).
    _order = 'sequence, default_code, name, id'

    @api.model
    def name_search(self, name='', domain=None, operator='ilike', limit=100):
        results = super().name_search(name, domain, operator, limit)
        if not name or operator not in POSITIVE_OPERATORS:
            return results
        exact = self.search_fetch(
            Domain(domain or Domain.TRUE)
            & Domain('default_code', '=ilike', escape_like(name.strip())),
            ['display_name'],
            limit=limit,
        )
        return merge_exact_first(exact, results, limit)

    @api.model
    def _get_fields_stock_barcode(self):
        """Expose the existing template sequence in the barcode product cache."""
        field_names = super()._get_fields_stock_barcode()
        return list(dict.fromkeys([*field_names, 'sequence']))
