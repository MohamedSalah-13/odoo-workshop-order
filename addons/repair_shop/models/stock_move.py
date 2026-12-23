from odoo import api, models

PART_FIELDS = frozenset({'product_id', 'product_uom', 'product_uom_qty', 'quantity', 'repair_line_type'})


class StockMove(models.Model):
    _inherit = 'stock.move'

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        moves.sudo().repair_id._raise_if_delivered()
        return moves

    def write(self, vals):
        if PART_FIELDS & vals.keys():
            self.sudo().repair_id._raise_if_delivered()
        return super().write(vals)


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.sudo().move_id.repair_id._raise_if_delivered()
        return lines

    def write(self, vals):
        if {'product_id', 'quantity', 'lot_id'} & vals.keys():
            self.sudo().move_id.repair_id._raise_if_delivered()
        return super().write(vals)
