from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal

STEPS = ('received', 'in_repair', 'ready', 'delivered')


class RepairPortal(CustomerPortal):

    @http.route('/my/repairs/<int:repair_id>', type='http', auth='public', website=True)
    def portal_repair_tracking(self, repair_id, access_token=None, **kwargs):
        try:
            repair_sudo = self._document_check_access('repair.order', repair_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        # The visitor scans the QR code without an account: use the customer's
        # language, the same one the receipt was printed in.
        lang = repair_sudo.partner_id.lang
        if lang and request.env.user._is_public():
            request.update_context(lang=lang)
            repair_sudo = repair_sudo.with_context(lang=lang)

        return request.render('repair_shop.portal_repair_tracking', self._prepare_tracking_values(repair_sudo))

    def _prepare_tracking_values(self, repair_sudo):
        status = repair_sudo.shop_status
        order_sudo = repair_sudo.sale_order_id
        # Waiting for approval is a pause within the first step, not a step of its own.
        current = STEPS.index(status) if status in STEPS else 0
        labels = dict(repair_sudo._fields['shop_status']._description_selection(repair_sudo.env))
        return {
            'repair': repair_sudo,
            'company': repair_sudo.company_id,
            'status_label': labels[status],
            'steps': [
                {'label': labels[step], 'reached': index <= current}
                for index, step in enumerate(STEPS)
            ],
            'quotation_url': order_sudo.get_portal_url() if order_sudo.state == 'sent' else False,
            'page_name': 'repair_tracking',
            'no_breadcrumbs': True,
        }
