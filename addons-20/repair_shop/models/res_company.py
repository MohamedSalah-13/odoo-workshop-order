from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # Text, not Html: translated Html shares one structure between languages, so
    # typing the Arabic terms would overwrite the English ones.
    repair_terms = fields.Text(
        'Repair Terms', translate=True,
        help='Printed at the bottom of every device intake receipt.')
