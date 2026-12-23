from odoo import api, fields, models


class ResPartner(models.Model):
    """أهم فكرة في أودو: نضيف حقولًا إلى موديل العميل الأصلي دون لمس كوده.

    لاحظ وجود _inherit بدون _name، ومعناه: عدّل الموديل الموجود ولا تنشئ جديدًا.
    """

    _inherit = 'res.partner'

    workshop_order_ids = fields.One2many('workshop.order', 'partner_id', 'طلبات الورشة')
    workshop_order_count = fields.Integer('عدد طلبات الورشة', compute='_compute_workshop_order_count')

    @api.depends('workshop_order_ids')
    def _compute_workshop_order_count(self):
        for partner in self:
            partner.workshop_order_count = len(partner.workshop_order_ids)

    def action_view_workshop_orders(self):
        """يفتح طلبات هذا العميل فقط."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'طلبات الورشة',
            'res_model': 'workshop.order',
            'view_mode': 'list,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id},
        }
