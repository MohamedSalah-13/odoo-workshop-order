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
