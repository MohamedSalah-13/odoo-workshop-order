from odoo.tests import tagged

from .common import RepairShopCommon

REPORT = 'repair_shop.report_intake_receipt'


@tagged('post_install', '-at_install', 'repair_shop_intake')
class TestIntake(RepairShopCommon):

    def _render(self, repair):
        html, _type = self.env['ir.actions.report'].with_user(self.front_desk)._render_qweb_html(REPORT, repair.ids)
        return html.decode()

    def test_receipt_content(self):
        self.env.company.with_context(lang='en_US').repair_terms = 'Devices are kept for 90 days.'
        repair = self._create_repair(
            device_serial='SN-42', accessories='Charger', device_condition='Cracked lid',
            reported_issue='Does not boot')
        html = self._render(repair)
        for text in (repair.name, 'Test Customer', 'Dell Latitude 5420', 'SN-42', 'Charger',
                     'Cracked lid', 'Does not boot', 'Devices are kept for 90 days.'):
            self.assertIn(text, html)
        self.assertIn('data:image/png;base64', html, 'The QR code is embedded in the page')

    def test_receipt_works_with_minimum_data(self):
        repair = self.env['repair.order'].with_user(self.front_desk).create({'device_description': 'Phone'})
        self.assertIn('Phone', self._render(repair))

    def test_receipt_uses_customer_language(self):
        self.env['res.lang']._activate_lang('ar_001')
        self.env['ir.module.module']._load_module_terms(['repair_shop'], ['ar_001'])
        repair = self._create_repair()
        self.assertIn('Intake Receipt', self._render(repair))
        self.partner.lang = 'ar_001'
        html = self._render(repair)
        self.assertIn('إيصال استلام', html)
        self.assertNotIn('Intake Receipt', html)

    def test_terms_are_independent_per_language(self):
        self.env['res.lang']._activate_lang('ar_001')
        self.env.company.with_context(lang='en_US').repair_terms = 'Kept for 90 days.'
        self.env.company.with_context(lang='ar_001').repair_terms = 'يُحفظ 90 يومًا.'
        repair = self._create_repair()
        self.assertIn('Kept for 90 days.', self._render(repair))
        self.partner.lang = 'ar_001'
        self.assertIn('يُحفظ 90 يومًا.', self._render(repair))

    def test_search_by_serial_number(self):
        repair = self._create_repair(device_serial='356938035643809')
        found = self.env['repair.order'].search([('device_serial', 'ilike', '35643809')])
        self.assertEqual(found, repair)

    def test_copy_does_not_keep_evidence(self):
        repair = self._create_repair(device_serial='SN-1')
        copy = repair.copy()
        self.assertFalse(copy.device_serial)
        self.assertFalse(copy.delivered_date)
        self.assertNotEqual(copy._portal_ensure_token(), repair._portal_ensure_token())
