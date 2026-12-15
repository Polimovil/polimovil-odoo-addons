from odoo import api, models
from odoo.fields import Domain


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _polimovil_supplier_domain(self, domain):
        if self.env.context.get("res_partner_search_mode") == "supplier":
            return list(Domain.AND([
                Domain(domain or []),
                Domain("supplier_rank", ">", 0),
            ]))
        return domain

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        return super().name_search(
            name=name,
            domain=self._polimovil_supplier_domain(domain),
            operator=operator,
            limit=limit,
        )

    @api.model
    def web_search_read(self, domain, *args, **kwargs):
        return super().web_search_read(
            self._polimovil_supplier_domain(domain), *args, **kwargs
        )
