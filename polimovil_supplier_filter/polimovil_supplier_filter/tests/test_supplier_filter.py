from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSupplierFilter(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partners = cls.env["res.partner"].with_context(
            res_partner_search_mode=False
        )
        cls.vendor, cls.customer, cls.both = cls.partners.create([
            {"name": "POLIMOVIL FILTER vendor", "supplier_rank": 1, "customer_rank": 0},
            {"name": "POLIMOVIL FILTER customer", "supplier_rank": 0, "customer_rank": 1},
            {"name": "POLIMOVIL FILTER both", "supplier_rank": 1, "customer_rank": 1},
        ])
        cls.scope = [("id", "in", (cls.vendor | cls.customer | cls.both).ids)]

    def test_name_search_supplier(self):
        result = self.partners.with_context(res_partner_search_mode="supplier").name_search(
            name="POLIMOVIL FILTER", domain=self.scope
        )
        self.assertEqual({row[0] for row in result}, {self.vendor.id, self.both.id})

    def test_name_search_neutral_and_customer(self):
        for mode in (False, "customer"):
            partner_model = self.partners.with_context(res_partner_search_mode=mode)
            result = partner_model.name_search(name="", domain=self.scope)
            self.assertIn(self.customer.id, {row[0] for row in result})

    def test_search_more_supplier(self):
        result = self.partners.with_context(res_partner_search_mode="supplier").web_search_read(
            domain=self.scope, specification={"id": {}}
        )
        self.assertEqual(
            {row["id"] for row in result["records"]},
            {self.vendor.id, self.both.id},
        )

    def test_search_more_neutral(self):
        result = self.partners.web_search_read(
            domain=self.scope, specification={"id": {}}
        )
        self.assertIn(self.customer.id, {row["id"] for row in result["records"]})
