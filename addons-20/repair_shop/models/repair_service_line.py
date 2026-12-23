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

    # Same as the parts: a technician's change reaches the sale order without write access to it.

    def _create_repair_linked_line(self):
        return super(RepairServiceLine, self.sudo())._create_repair_linked_line()

    def _update_repair_linked_line(self):
        return super(RepairServiceLine, self.sudo())._update_repair_linked_line()

    @api.ondelete(at_uninstall=True)
    def _unlink_repair_service_line(self):
        return super(RepairServiceLine, self.sudo())._unlink_repair_service_line()
