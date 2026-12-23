from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from .common import RepairShopCommon


@tagged('post_install', '-at_install', 'repair_shop_handover')
class TestHandover(RepairShopCommon):

    def _deliver(self, with_sale=True):
        repair = self._create_repair()
        if with_sale:
            self._create_confirmed_sale(repair)
        self._finish(repair)
        repair.action_deliver()
        return repair

    def test_deliver_records_who_and_when(self):
        repair = self._deliver()
        self.assertTrue(repair.delivered_date)
        self.assertEqual(repair.delivered_by_id, self.front_desk)
        self.assertEqual(repair.shop_status, 'delivered')
        self.assertTrue(repair.sale_order_id.locked)

    def test_cannot_deliver_unfinished_repair(self):
        repair = self._create_repair()
        with self.assertRaises(ValidationError):
            repair.action_deliver()

    def test_cannot_deliver_twice(self):
        repair = self._deliver(with_sale=False)
        with self.assertRaises(UserError):
            repair.action_deliver()

    def test_cancelled_device_can_be_returned(self):
        repair = self._create_repair()
        repair.action_repair_cancel()
        repair.action_deliver()
        self.assertEqual(repair.shop_status, 'delivered')
        with self.assertRaises(UserError):
            repair.action_repair_cancel_draft()

    def test_open_quotation_blocks_handover(self):
        repair = self._create_repair()
        repair.action_create_sale_order()
        self._finish(repair)
        with self.assertRaises(UserError):
            repair.action_deliver()
        repair.sale_order_id.action_confirm()
        repair.action_deliver()
        self.assertTrue(repair.delivered_date)

    def test_delivered_order_is_frozen_for_everyone(self):
        repair = self._deliver()
        for user in (self.technician, self.front_desk, self.manager):
            # The technician only reaches the order when it is assigned to them.
            repair.sudo().user_id = self.technician
            for values in (
                {'state': 'draft'},
                {'device_description': 'Another device'},
                {'device_condition': 'It was already broken'},
                {'partner_id': self.env.user.partner_id.id},
                {'under_warranty': True},
                {'move_ids': [(5, 0, 0)]},
            ):
                with self.subTest(user=user.login, values=values), self.assertRaises(UserError):
                    repair.with_user(user).write(values)

    def test_delivered_parts_are_frozen(self):
        repair = self._deliver()
        move = repair.move_ids
        with self.assertRaises(UserError):
            move.write({'quantity': 5})
        with self.assertRaises(UserError):
            move.move_line_ids.write({'quantity': 5})
        with self.assertRaises(UserError):
            self.env['stock.move'].with_user(self.manager).create({
                'repair_id': repair.id, 'product_id': self.part.id,
                'product_uom_qty': 1, 'repair_line_type': 'add',
            })

    def test_delivered_services_are_frozen(self):
        labour = self.env['product.product'].create({
            'name': 'Labour', 'type': 'service', 'list_price': 40.0, 'taxes_id': [(5, 0, 0)]})
        repair = self._create_repair(
            repair_service_line_ids=[(0, 0, {'product_id': labour.id, 'quantity': 1})])
        order = self._create_confirmed_sale(repair)
        self._finish(repair)
        repair.action_deliver()
        self.assertEqual(order.amount_total, 140.0)
        line = repair.repair_service_line_ids
        with self.assertRaises(UserError):
            line.write({'quantity': 5})
        with self.assertRaises(UserError):
            line.unlink()
        with self.assertRaises(UserError):
            line.create({'repair_id': repair.id, 'product_id': labour.id, 'quantity': 1})

    def test_delivered_price_is_frozen(self):
        order = self._deliver().sale_order_id.with_user(self.manager)
        for values in ({'price_unit': 1.0}, {'discount': 50.0}, {'product_uom_qty': 9}):
            with self.subTest(values=values), self.assertRaises(UserError):
                order.order_line.write(values)
        with self.assertRaises(UserError):
            order.write({'order_line': [(0, 0, {'product_id': self.part.id})]})
        with self.assertRaises(UserError):
            order.action_unlock()
        self.assertEqual(order.amount_total, 100.0)

    def test_price_is_frozen_without_the_handover_button(self):
        repair = self._create_repair()
        order = self._create_confirmed_sale(repair)
        self._finish(repair)
        repair.write({'delivered_date': fields.Datetime.now()})  # as an API client could do
        self.assertFalse(order.locked)
        with self.assertRaises(UserError):
            order.order_line.write({'price_unit': 1.0})

    def test_notes_and_invoice_still_work_after_handover(self):
        repair = self._deliver()
        repair.internal_notes = 'Customer called, all good.'
        invoice = repair.sale_order_id.sudo()._create_invoices()
        self.assertEqual(invoice.amount_total, 100.0)

    def test_only_manager_can_undo(self):
        repair = self._deliver()
        with self.assertRaises(AccessError):
            repair.with_user(self.front_desk).action_undo_delivery()
        with self.assertRaises(AccessError):
            repair.with_user(self.front_desk).write({'delivered_date': False})
        repair.with_user(self.manager).action_undo_delivery()
        self.assertFalse(repair.delivered_date)
        self.assertEqual(repair.shop_status, 'ready')
        self.assertFalse(repair.sale_order_id.locked)
        repair.device_condition = 'Corrected'

    def test_shared_sale_order_locks_with_last_device(self):
        first, second = self._create_repair(), self._create_repair()
        order = self._create_confirmed_sale(first)
        second.sudo().sale_order_id = order
        self._finish(first)
        self._finish(second)
        first.action_deliver()
        self.assertFalse(order.locked, 'The second device is still in the shop')
        second.action_deliver()
        self.assertTrue(order.locked)

    def test_status_follows_repair_and_quotation(self):
        repair = self._create_repair()
        self.assertEqual(repair.shop_status, 'received')
        repair.action_create_sale_order()
        self.assertEqual(repair.shop_status, 'received', 'A draft quotation is not visible to the customer')
        repair.sale_order_id.action_quotation_sent()
        self.assertEqual(repair.shop_status, 'waiting_approval')
        repair.sale_order_id.action_confirm()
        repair.action_validate()
        self.assertEqual(repair.shop_status, 'in_repair')
        self.assertGreaterEqual(fields.Datetime.now(), repair.received_date)
