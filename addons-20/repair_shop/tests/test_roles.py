from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged

from .common import RepairShopCommon


@tagged('post_install', '-at_install', 'repair_shop_roles')
class TestRoles(RepairShopCommon):

    def _visible_to(self, user, repairs):
        return self.env['repair.order'].with_user(user).search([('id', 'in', repairs.ids)])

    def test_technician_sees_own_and_unassigned(self):
        mine = self._create_repair(user_id=self.technician.id)
        unassigned = self._create_repair()
        theirs = self._create_repair(user_id=self.other_technician.id)
        everything = mine | unassigned | theirs
        self.assertFalse(unassigned.user_id, 'Front desk intake goes to the unassigned queue')
        self.assertEqual(self._visible_to(self.technician, everything), mine | unassigned)
        self.assertEqual(self._visible_to(self.front_desk, everything), everything)
        self.assertEqual(self._visible_to(self.manager, everything), everything)
        with self.assertRaises(AccessError):
            theirs.with_user(self.technician).read(['device_description'])

    def test_technician_keeps_own_intake(self):
        self.assertEqual(self._create_repair(user=self.technician).user_id, self.technician)

    def test_plain_inventory_user_is_not_restricted(self):
        stock_user = new_test_user(self.env, login='stock_only', groups='stock.group_stock_user')
        repair = self._create_repair(user_id=self.technician.id)
        self.assertEqual(self._visible_to(stock_user, repair), repair)

    def test_technician_works_but_cannot_hand_over(self):
        repair = self._create_repair(user_id=self.technician.id).with_user(self.technician)
        self._finish(repair)
        with self.assertRaises(AccessError):
            repair.action_deliver()
        with self.assertRaises(AccessError):
            repair.write({'delivered_date': '2026-01-01 10:00:00'})

    def test_front_desk_registers_customer_and_quotes(self):
        partner = self.env['res.partner'].with_user(self.front_desk).create({'name': 'Walk-in'})
        repair = self._create_repair(partner_id=partner.id)
        repair.action_create_sale_order()
        self.assertEqual(repair.sale_order_id.amount_total, 100.0)

    def test_technician_cannot_change_price_or_approve(self):
        repair = self._create_repair(user_id=self.technician.id)
        repair.action_create_sale_order()
        order = repair.sale_order_id
        as_technician = order.with_user(self.technician)
        self.assertEqual(as_technician.amount_total, 100.0)
        with self.assertRaises(AccessError):
            as_technician.order_line.write({'price_unit': 1.0})
        with self.assertRaises(AccessError):
            as_technician.order_line.write({'product_uom_qty': 0.0})
        with self.assertRaises(AccessError):
            as_technician.action_confirm()
        with self.assertRaises(AccessError):
            repair.with_user(self.technician).under_warranty = True
        order.with_user(self.front_desk).order_line.price_unit = 80.0
        self.assertEqual(order.amount_total, 80.0)
        repair.with_user(self.front_desk).under_warranty = True
        self.assertEqual(order.amount_total, 0.0)

    def test_technician_adds_part_to_quotation(self):
        repair = self._create_repair(user_id=self.technician.id)
        repair.action_create_sale_order()
        order = repair.sale_order_id
        # The price sent by the technician is ignored.
        repair.with_user(self.technician).move_ids = [(0, 0, {
            'product_id': self.part.id, 'product_uom_qty': 1, 'repair_line_type': 'add', 'price_unit': 1.0})]
        self.assertEqual(order.amount_total, 200.0)
        repair.move_ids[0].with_user(self.technician).product_uom_qty = 3
        self.assertEqual(order.amount_total, 400.0)
        repair.with_user(self.technician).action_repair_cancel()
        self.assertEqual(order.amount_total, 0.0)

    def test_other_stock_moves_keep_their_cost(self):
        stock_user = new_test_user(self.env, login='stock_cost', groups='stock.group_stock_user')
        move = self.env['stock.move'].create({
            'product_id': self.part.id, 'product_uom_qty': 1, 'price_unit': 7.0,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.env.ref('stock.stock_location_stock').id})
        move.with_user(stock_user)._action_cancel()
        self.assertEqual(move.price_unit, 7.0)

    def test_technician_finishes_repair_created_from_sale(self):
        service = self.env['product.product'].create({'name': 'Repair service', 'type': 'service'})
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {'product_id': service.id, 'product_uom_qty': 1})]})
        repair = self._create_repair(user_id=self.technician.id)
        repair.write({'sale_order_id': order.id, 'sale_order_line_id': order.order_line.id})
        self._finish(repair.with_user(self.technician))
        self.assertEqual(order.order_line.filtered(lambda line: line.product_id == service).qty_delivered, 1.0)

    def test_technician_adds_service_to_quotation(self):
        labour = self.env['product.product'].create({
            'name': 'Labour', 'type': 'service', 'list_price': 40.0, 'taxes_id': [(5, 0, 0)]})
        repair = self._create_repair(user_id=self.technician.id)
        repair.action_create_sale_order()
        repair.with_user(self.technician).repair_service_line_ids = [
            (0, 0, {'product_id': labour.id, 'quantity': 1})]
        self.assertEqual(repair.sale_order_id.amount_total, 140.0)
        repair.with_user(self.technician).repair_service_line_ids.quantity = 2
        self.assertEqual(repair.sale_order_id.amount_total, 180.0)
        repair.with_user(self.technician).repair_service_line_ids.unlink()
        self.assertEqual(repair.sale_order_id.amount_total, 100.0)

    def test_only_manager_deletes(self):
        for user in (self.technician, self.front_desk):
            repair = self._create_repair()
            with self.subTest(user=user.login), self.assertRaises(UserError):
                repair.with_user(user).unlink()
        repair = self._create_repair()
        repair.action_repair_cancel()
        repair.with_user(self.manager).unlink()
        self.assertFalse(repair.exists())

    def test_finished_repair_is_never_deleted(self):
        repair = self._create_repair()
        self._finish(repair)
        with self.assertRaises(UserError):
            repair.with_user(self.manager).unlink()
