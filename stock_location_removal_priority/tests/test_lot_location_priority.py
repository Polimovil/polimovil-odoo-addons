from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestLotLocationPriority(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.strategy = cls.env.ref(
            "stock_location_removal_priority.removal_location_priority"
        )
        cls.parent = cls.env["stock.location"].create({
            "name": "Test lot priority parent", "usage": "view",
            "removal_strategy_id": cls.strategy.id,
        })
        cls.picking = cls.env["stock.location"].create({
            "name": "Test picking shelf", "usage": "internal",
            "location_id": cls.parent.id, "removal_priority": 2,
        })
        cls.reserve = cls.env["stock.location"].create({
            "name": "Test reserve shelf", "usage": "internal",
            "location_id": cls.parent.id, "removal_priority": 10,
        })
        cls.product = cls.env["product.product"].create({
            "name": "Test tracked wheel", "is_storable": True, "tracking": "lot",
        })
        cls.preferred = cls.env["stock.lot"].create({
            "name": "Test Inter", "product_id": cls.product.id,
            "lot_removal_priority": 1,
        })
        cls.other = cls.env["stock.lot"].create({
            "name": "Test Other", "product_id": cls.product.id,
            "lot_removal_priority": 5,
        })
        quant = cls.env["stock.quant"]
        quant._update_available_quantity(
            cls.product, cls.picking, 4, lot_id=cls.preferred,
        )
        quant._update_available_quantity(
            cls.product, cls.reserve, 12, lot_id=cls.preferred,
        )
        quant._update_available_quantity(
            cls.product, cls.picking, 200, lot_id=cls.other,
        )

    def test_preferred_lot_beats_location(self):
        reservations = self.env["stock.quant"]._get_reserve_quantity(
            self.product, self.parent, 12,
        )
        self.assertEqual(
            [(q.location_id, q.lot_id, amount) for q, amount in reservations],
            [(self.picking, self.preferred, 4),
             (self.reserve, self.preferred, 8)],
        )

    def test_specific_lot_is_not_substituted(self):
        reservations = self.env["stock.quant"]._get_reserve_quantity(
            self.product, self.parent, 3, lot_id=self.other,
        )
        self.assertEqual(
            [(q.lot_id, amount) for q, amount in reservations],
            [(self.other, 3)],
        )

    def test_strict_location_preserves_requested_lot(self):
        quants = self.env["stock.quant"]._gather(
            self.product, self.reserve, lot_id=self.preferred, strict=True,
        )
        self.assertTrue(quants)
        self.assertEqual(quants[0].lot_id, self.preferred)

    def test_priority_bounds(self):
        for value in (0, 11):
            with self.assertRaises(ValidationError):
                self.other.lot_removal_priority = value
