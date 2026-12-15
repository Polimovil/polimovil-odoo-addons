from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    # Campo exclusivamente de proveedor. Los demás atributos originales
    # (incluido check_company) se conservan por herencia.
    partner_id = fields.Many2one(domain="[('supplier_rank', '>', 0)]")


class ProductSupplierinfo(models.Model):
    _inherit = "product.supplierinfo"

    # También cubre el selector dentro de la ficha de producto.
    partner_id = fields.Many2one(domain="[('supplier_rank', '>', 0)]")
