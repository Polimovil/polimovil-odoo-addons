from odoo import api, models
from odoo.fields import Domain

from ._exact import POSITIVE_OPERATORS, escape_like, merge_exact_first


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # Original Odoo 19: "is_favorite desc, name"
    _order = 'sequence, name, id'

    @api.model
    def name_search(self, name='', domain=None, operator='ilike', limit=100):
        results = super().name_search(name, domain, operator, limit)
        if not name or operator not in POSITIVE_OPERATORS:
            return results
        code = escape_like(name.strip())
        exact = self.search_fetch(
            Domain(domain or Domain.TRUE) & (
                Domain('default_code', '=ilike', code)
                | Domain('product_variant_ids.default_code', '=ilike', code)
            ),
            ['display_name'],
            limit=limit,
        )
        return merge_exact_first(exact, results, limit)
