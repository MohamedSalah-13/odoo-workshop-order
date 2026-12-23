from odoo import _, api, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def write(self, vals):
        if 'locked' in vals and not vals['locked']:
            self._raise_if_repair_delivered()
        return super().write(vals)

    def _is_repair_delivered(self):
        """True once every device repaired under this order has left the shop."""
        self.ensure_one()
        repairs = self.sudo().repair_order_ids
        return bool(repairs) and all(repairs.mapped('delivered_date'))

    def _raise_if_repair_delivered(self):
        for order in self:
            if order._is_repair_delivered():
                raise UserError(_(
                    'The repaired device of order %s was already handed over. '
                    'A repair manager must undo the handover first.', order.name))


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # The order lock alone is not enough: standard Odoo still accepts new lines and
    # discounts on a locked order, and the lock is only set by the handover button.

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.filtered(
            lambda line: not line.display_type and not line.is_downpayment
        ).order_id._raise_if_repair_delivered()
        return lines

    def write(self, vals):
        if {'discount', *self._get_protected_fields()} & vals.keys():
            self.filtered(lambda line: not line.is_downpayment).order_id._raise_if_repair_delivered()
        return super().write(vals)
