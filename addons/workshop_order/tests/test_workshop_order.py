from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestWorkshopOrder(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # نختبر بمستخدم عادي وليس المدير، لنتأكد أن ملف الصلاحيات صحيح.
        cls.technician = new_test_user(cls.env, login='workshop_tech', groups='base.group_user')
        cls.partner = cls.env['res.partner'].create({'name': 'عميل تجريبي'})

    def _create_order(self, lines=((1, 100.0), (2, 25.5))):
        return self.env['workshop.order'].with_user(self.technician).create({
            'partner_id': self.partner.id,
            'device': 'لابتوب',
            'line_ids': [
                (0, 0, {'name': 'بند', 'quantity': quantity, 'price_unit': price})
                for quantity, price in lines
            ],
        })

    def test_number_and_total(self):
        first, second = self._create_order(), self._create_order()
        self.assertTrue(first.name.startswith('WO/'))
        self.assertNotEqual(first.name, second.name)
        self.assertEqual(first.amount_total, 151.0)
        first.line_ids[0].price_unit = 200.0
        self.assertEqual(first.amount_total, 251.0)

    def test_full_workflow(self):
        order = self._create_order()
        order.action_start()
        order.action_done()
        self.assertFalse(order.date_delivered)
        order.action_deliver()
        self.assertEqual(order.state, 'delivered')
        self.assertTrue(order.date_delivered)

    def test_cannot_skip_steps(self):
        order = self._create_order()
        with self.assertRaises(UserError):
            order.action_deliver()
        self.assertEqual(order.state, 'draft')

    def test_done_requires_lines(self):
        order = self._create_order(lines=())
        order.action_start()
        with self.assertRaises(UserError):
            order.action_done()

    def test_invalid_amounts(self):
        with self.assertRaises(ValidationError):
            self._create_order(lines=((0, 10.0),))
        with self.assertRaises(ValidationError):
            self._create_order(lines=((1, -5.0),))

    def test_delete_rules(self):
        order = self._create_order()
        order.action_start()
        with self.assertRaises(UserError):
            order.unlink()
        order.action_cancel()
        order.unlink()
        self.assertFalse(order.exists())

    def test_partner_button(self):
        order = self._create_order()
        self.assertEqual(self.partner.workshop_order_count, 1)
        action = self.partner.action_view_workshop_orders()
        self.assertEqual(self.env['workshop.order'].search(action['domain']).ids, order.ids)

    def test_report(self):
        order = self._create_order()
        html, _type = self.env['ir.actions.report']._render_qweb_html(
            'workshop_order.report_workshop_order', order.ids)
        text = html.decode()
        self.assertIn(order.name, text)
        self.assertIn('الإجمالي المستحق', text)
