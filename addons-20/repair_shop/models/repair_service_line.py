from odoo import api, models


class RepairServiceLine(models.Model):
    _inherit = 'repair.service.line'

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.sudo().repair_id._raise_if_delivered()
        return lines

    def write(self, vals):
        if {'product_id', 'uom_id', 'quantity', 'description', 'repair_id'} & vals.keys():
            self.sudo().repair_id._raise_if_delivered()
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_delivered(self):
        self.sudo().repair_id._raise_if_delivered()
