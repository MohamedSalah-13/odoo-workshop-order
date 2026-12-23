from odoo import Command
from odoo.tests import TransactionCase, new_test_user


class RepairShopCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.technician = new_test_user(
            cls.env, login='shop_tech', groups='repair_shop.group_repair_technician')
        cls.other_technician = new_test_user(
            cls.env, login='shop_tech_2', groups='repair_shop.group_repair_technician')
        cls.front_desk = new_test_user(
            cls.env, login='shop_desk', groups='repair_shop.group_repair_front_desk')
        cls.manager = new_test_user(
            cls.env, login='shop_manager', groups='repair_shop.group_repair_manager')
        # Explicit, because the default language depends on how the database was created.
        cls.env['res.lang']._activate_lang('en_US')
        cls.partner = cls.env['res.partner'].create({
            'name': 'Test Customer', 'phone': '0100000000', 'lang': 'en_US'})
        cls.part = cls.env['product.product'].create({
            'name': 'Screen', 'type': 'consu', 'list_price': 100.0, 'taxes_id': [Command.clear()]})

    def _create_repair(self, user=None, **values):
        return self.env['repair.order'].with_user(user or self.front_desk).create({
            'partner_id': self.partner.id,
            'device_description': 'Dell Latitude 5420',
            'move_ids': [Command.create({
                'product_id': self.part.id,
                'product_uom_qty': 1,
                'repair_line_type': 'add',
            })],
            **values,
        })

    def _finish(self, repair):
        repair.action_validate()
        repair.action_repair_start()
        for move in repair.move_ids:
            move.quantity = move.product_uom_qty
        repair.action_repair_end()
        self.assertEqual(repair.state, 'done')

    def _create_confirmed_sale(self, repair):
        repair.action_create_sale_order()
        repair.sale_order_id.action_confirm()
        return repair.sale_order_id
