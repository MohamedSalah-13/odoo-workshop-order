from odoo.tests import HttpCase, tagged

from .common import RepairShopCommon


@tagged('post_install', '-at_install', 'repair_shop_tracking')
class TestTracking(RepairShopCommon, HttpCase):

    def test_page_opens_with_token_only(self):
        repair = self._create_repair(reported_issue='Does not boot')
        repair.internal_notes = 'secret note'
        response = self.url_open(repair.get_portal_url())
        self.assertEqual(response.status_code, 200)
        self.assertIn(repair.name, response.text)
        self.assertIn('Dell Latitude 5420', response.text)
        self.assertNotIn('secret note', response.text)
        self.assertNotIn(self.partner.phone, response.text)

        other = self._create_repair()
        for url in (
            f'/my/repairs/{repair.id}',
            f'/my/repairs/{repair.id}?access_token=wrong',
            f'/my/repairs/{other.id}?access_token={repair.access_token}',
            '/my/repairs/999999999?access_token=wrong',
        ):
            with self.subTest(url=url):
                self.assertNotIn('Dell Latitude 5420', self.url_open(url).text)

    def test_quotation_link_only_when_sent(self):
        repair = self._create_repair()
        repair.action_create_sale_order()
        order = repair.sale_order_id
        self.assertNotIn('/my/orders/', self.url_open(repair.get_portal_url()).text)
        order.action_quotation_sent()
        page = self.url_open(repair.get_portal_url()).text
        self.assertIn(f'/my/orders/{order.id}', page)
        quotation = self.url_open(order.get_portal_url())
        self.assertIn(order.name, quotation.text)

    def test_every_status_renders(self):
        repair = self._create_repair()
        self._finish(repair)
        self.assertIn('Ready for Pickup', self.url_open(repair.get_portal_url()).text)
        repair.action_deliver()
        self.assertIn('Handed Over On', self.url_open(repair.get_portal_url()).text)
        cancelled = self._create_repair()
        cancelled.action_repair_cancel()
        self.assertIn('was cancelled', self.url_open(cancelled.get_portal_url()).text)

    def test_page_uses_customer_language(self):
        self.env['res.lang']._activate_lang('ar_001')
        self.env['ir.module.module']._load_module_terms(['repair_shop'], ['ar_001'])
        self.partner.lang = 'ar_001'
        page = self.url_open(self._create_repair().get_portal_url()).text
        self.assertIn('أمر الإصلاح', page)
        self.assertIn('dir="rtl"', page)
