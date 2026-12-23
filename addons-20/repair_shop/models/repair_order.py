from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

GROUP_TECHNICIAN = 'repair_shop.group_repair_technician'
GROUP_FRONT_DESK = 'repair_shop.group_repair_front_desk'
GROUP_MANAGER = 'repair_shop.group_repair_manager'

# What the customer agreed to and received. Frozen on the server once the device
# has left the shop; a manager has to undo the handover to correct it.
FROZEN_AFTER_HANDOVER = frozenset({
    'name', 'state', 'company_id', 'partner_id', 'received_date',
    'device_description', 'device_serial', 'reported_issue', 'accessories',
    'device_condition', 'intake_signature',
    'product_id', 'product_qty', 'uom_id', 'lot_id', 'under_warranty', 'move_ids', 'repair_service_line_ids',
    'sale_order_id', 'sale_order_line_id',
})
HANDOVER_FIELDS = frozenset({'delivered_date', 'delivered_by_id'})


class RepairOrder(models.Model):
    _name = 'repair.order'
    _inherit = ['repair.order', 'portal.mixin']

    # Front desk staff rarely do the repair themselves: leave the order in the
    # unassigned queue, which every technician can see, until someone takes it.
    user_id = fields.Many2one(default=lambda self: self._default_user_id())

    received_date = fields.Datetime(
        'Received On', default=fields.Datetime.now, required=True, copy=False)
    device_description = fields.Char('Device', tracking=True, help='Brand and model, as the customer describes it.')
    device_serial = fields.Char('IMEI / Serial Number', tracking=True, copy=False, index='trigram')
    reported_issue = fields.Text('Reported Problem')
    accessories = fields.Char('Accessories Received')
    device_condition = fields.Text('Condition on Arrival')
    intake_signature = fields.Image(
        'Customer Signature', copy=False, max_width=1024, max_height=1024)

    delivered_date = fields.Datetime('Handed Over On', readonly=True, copy=False, tracking=True)
    delivered_by_id = fields.Many2one('res.users', 'Handed Over By', readonly=True, copy=False)
    shop_status = fields.Selection(
        [
            ('received', 'Received'),
            ('waiting_approval', 'Waiting for Approval'),
            ('in_repair', 'In Repair'),
            ('ready', 'Ready for Pickup'),
            ('delivered', 'Delivered'),
            ('cancelled', 'Cancelled'),
        ],
        'Shop Status', compute='_compute_shop_status', store=True, index=True)

    @api.model
    def _default_user_id(self):
        if self.env.user.has_group(GROUP_FRONT_DESK):
            return False
        return self.env.user

    @api.depends('state', 'delivered_date', 'sale_order_id.state')
    def _compute_shop_status(self):
        for repair in self:
            if repair.delivered_date:
                repair.shop_status = 'delivered'
            elif repair.state == 'cancel':
                repair.shop_status = 'cancelled'
            elif repair.state == 'done':
                repair.shop_status = 'ready'
            elif repair.sale_order_id.state == 'sent':
                repair.shop_status = 'waiting_approval'
            elif repair.state == 'confirmed':
                repair.shop_status = 'in_repair'
            else:
                repair.shop_status = 'received'

    def _compute_access_url(self):
        super()._compute_access_url()
        for repair in self:
            repair.access_url = f'/my/repairs/{repair.id}'

    @api.constrains('delivered_date', 'state')
    def _check_delivered_state(self):
        for repair in self:
            if repair.delivered_date and repair.state not in ('done', 'cancel'):
                raise ValidationError(_(
                    'Repair %s must be finished or cancelled before the device is handed over.', repair.name))

    def write(self, vals):
        delivered = self.filtered('delivered_date')
        if HANDOVER_FIELDS & vals.keys():
            # Checked here and not only in the buttons, so the API obeys the same rule.
            self._check_shop_group(GROUP_MANAGER if delivered else GROUP_FRONT_DESK)
        if FROZEN_AFTER_HANDOVER & vals.keys():
            delivered._raise_if_delivered()
        # Warranty sets the quoted prices to zero.
        if 'under_warranty' in vals and self.sudo().sale_order_id and self.env.user.has_group(GROUP_TECHNICIAN):
            self._check_shop_group(GROUP_FRONT_DESK)
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_by_manager(self):
        if not self.env.user.has_group(GROUP_MANAGER) and not self.env.is_superuser():
            raise UserError(_('Only a repair manager can delete a repair order. Cancel it instead.'))
        if any(repair.state == 'done' or repair.delivered_date for repair in self):
            raise UserError(_('A finished or delivered repair order cannot be deleted.'))

    def _check_shop_group(self, group):
        if not self.env.user.has_group(group) and not self.env.is_superuser():
            raise AccessError(_(
                'This action requires the "%s" role.', self.env.ref(group).sudo().name))

    def _raise_if_delivered(self):
        delivered = self.filtered('delivered_date')
        if delivered:
            raise UserError(_(
                'The device of %s was already handed over. A repair manager must undo the handover first.',
                ', '.join(delivered.mapped('name'))))

    def _with_sale_rights(self):
        """A repair created from a sale order updates its line, which a technician cannot write."""
        self.check_access('write')
        return self.sudo() if self.sudo().sale_order_line_id else self

    def action_repair_done(self):
        return super(RepairOrder, self._with_sale_rights()).action_repair_done()

    def action_repair_cancel(self):
        return super(RepairOrder, self._with_sale_rights()).action_repair_cancel()

    def action_deliver(self):
        """Hand the device over, repaired or not, and freeze the order."""
        self._raise_if_delivered()
        for repair in self:
            if repair.state == 'done' and repair.sale_order_id.state in ('draft', 'sent'):
                raise UserError(_(
                    'Confirm or cancel quotation %(quotation)s before handing over %(repair)s.',
                    quotation=repair.sale_order_id.name, repair=repair.name))
        self.write({
            'delivered_date': fields.Datetime.now(),
            'delivered_by_id': self.env.user.id,
        })
        self.sale_order_id.filtered(
            lambda order: order.state == 'sale' and not order.locked and order._is_repair_delivered()
        ).action_lock()
        return True

    def action_undo_delivery(self):
        """Manager only (see write): reopen a delivered order to correct it."""
        self.write({'delivered_date': False, 'delivered_by_id': False})
        self.sale_order_id.filtered('locked').action_unlock()
        return True

    def action_open_tracking_page(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': self.get_portal_url(), 'target': 'new'}

    def _get_tracking_url(self):
        """Absolute link printed as a QR code on the intake receipt."""
        self.ensure_one()
        return self.get_base_url() + self.get_portal_url()
