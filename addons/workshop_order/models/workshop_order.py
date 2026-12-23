from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

NEW_NAME = 'جديد'


class WorkshopOrder(models.Model):
    """طلب صيانة. كل كلاس هنا يصبح جدولًا في PostgreSQL (الاسم: workshop_order)."""

    _name = 'workshop.order'
    _description = 'طلب صيانة'
    _inherit = ['mail.thread']  # يضيف سجل المتابعة والرسائل أسفل الشاشة
    _order = 'id desc'

    name = fields.Char('رقم الطلب', default=NEW_NAME, readonly=True, copy=False)
    # Many2one: كل طلب له عميل واحد (مثل @ManyToOne في Hibernate).
    partner_id = fields.Many2one('res.partner', 'العميل', required=True, tracking=True)
    device = fields.Char('الجهاز', required=True)
    problem = fields.Text('وصف العطل')
    user_id = fields.Many2one(
        'res.users', 'الفني', tracking=True,
        default=lambda self: self.env.user,
        domain=[('share', '=', False)],
    )
    date_received = fields.Date('تاريخ الاستلام', default=fields.Date.context_today, required=True)
    date_delivered = fields.Date('تاريخ التسليم', readonly=True, copy=False)

    # One2many: الطرف الآخر من العلاقة، أي بنود هذا الطلب.
    line_ids = fields.One2many('workshop.order.line', 'order_id', 'البنود', copy=True)
    currency_id = fields.Many2one(
        'res.currency', 'العملة', required=True,
        default=lambda self: self.env.company.currency_id,
    )
    # حقل محسوب: store=True يحفظه في قاعدة البيانات ليصلح للبحث والتجميع.
    amount_total = fields.Monetary('الإجمالي', compute='_compute_amount_total', store=True)

    state = fields.Selection(
        [
            ('draft', 'جديد'),
            ('in_progress', 'قيد الإصلاح'),
            ('done', 'جاهز للتسليم'),
            ('delivered', 'تم التسليم'),
            ('cancelled', 'ملغي'),
        ],
        'الحالة', default='draft', required=True, readonly=True, copy=False, tracking=True,
    )

    # أودو يعيد الحساب تلقائيًا كلما تغير أي حقل مذكور في depends.
    @api.depends('line_ids.subtotal')
    def _compute_amount_total(self):
        for order in self:
            order.amount_total = sum(order.line_ids.mapped('subtotal'))

    @api.model_create_multi
    def create(self, vals_list):
        """نعطي كل طلب جديد رقمًا مسلسلًا قبل حفظه."""
        for vals in vals_list:
            if vals.get('name', NEW_NAME) == NEW_NAME:
                vals['name'] = self.env['ir.sequence'].next_by_code('workshop.order') or NEW_NAME
        return super().create(vals_list)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft_or_cancelled(self):
        if any(order.state not in ('draft', 'cancelled') for order in self):
            raise UserError('لا يمكن حذف طلب بدأ العمل عليه. قم بإلغائه أولًا.')

    def _change_state(self, new_state, allowed_from):
        """كل الأزرار تمر من هنا لمنع القفز بين الحالات. لاحظ: write المباشر على state لا يمر من هنا."""
        for order in self:
            if order.state not in allowed_from:
                raise UserError('لا يمكن تنفيذ هذه الخطوة على الطلب %s في حالته الحالية.' % order.name)
        self.write({'state': new_state})

    # الدوال التالية تستدعيها أزرار الشاشة بالاسم نفسه.
    # return True ضرورية للـ API: بروتوكول XML-RPC لا يقبل None ويعيد خطأ رغم نجاح العملية.
    def action_start(self):
        self._change_state('in_progress', ('draft',))
        return True

    def action_done(self):
        for order in self:
            if not order.line_ids:
                raise UserError('أضف بندًا واحدًا على الأقل قبل إنهاء الطلب %s.' % order.name)
        self._change_state('done', ('in_progress',))
        return True

    def action_deliver(self):
        self._change_state('delivered', ('done',))
        self.write({'date_delivered': fields.Date.context_today(self)})
        return True

    def action_cancel(self):
        self._change_state('cancelled', ('draft', 'in_progress', 'done'))
        return True

    def action_reset(self):
        self._change_state('draft', ('cancelled',))
        return True


class WorkshopOrderLine(models.Model):
    """بند داخل الطلب: قطعة غيار أو أجرة عمل."""

    _name = 'workshop.order.line'
    _description = 'بند طلب صيانة'

    # ondelete='cascade': حذف الطلب يحذف بنوده.
    order_id = fields.Many2one('workshop.order', 'الطلب', required=True, ondelete='cascade', index=True)
    name = fields.Char('البيان', required=True)
    quantity = fields.Float('الكمية', default=1.0, required=True)
    currency_id = fields.Many2one(related='order_id.currency_id')
    price_unit = fields.Monetary('السعر', required=True)
    subtotal = fields.Monetary('الإجمالي', compute='_compute_subtotal', store=True)

    @api.depends('quantity', 'price_unit')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.price_unit

    @api.constrains('quantity', 'price_unit')
    def _check_amounts(self):
        for line in self:
            if line.quantity <= 0:
                raise ValidationError('الكمية يجب أن تكون أكبر من صفر.')
            if line.price_unit < 0:
                raise ValidationError('السعر لا يمكن أن يكون سالبًا.')
