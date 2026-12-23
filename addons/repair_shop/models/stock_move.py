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

    def _with_sale_rights(self):
        """Technicians change parts, never sale orders: quantities get there at the standard price."""
        moves = self.sudo()
        if not self.env.su and not self.env.user.has_group('sales_team.group_sale_salesman'):
            moves.filtered(
                lambda move: move.repair_id and move.price_unit and not move.sale_line_id and move.state != 'done'
            ).price_unit = 0.0
        return moves

    def _create_repair_sale_order_line(self):
        return super(StockMove, self._with_sale_rights())._create_repair_sale_order_line()

    def _update_repair_sale_order_line(self):
        return super(StockMove, self._with_sale_rights())._update_repair_sale_order_line()

    def _clean_repair_sale_order_line(self):
        return super(StockMove, self._with_sale_rights())._clean_repair_sale_order_line()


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
