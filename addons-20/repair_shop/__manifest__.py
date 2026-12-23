{
    'name': 'Repair Shop: Device Intake, Handover & Customer Tracking',
    'summary': 'Intake receipt with QR code, customer tracking page, shop roles '
               'and tamper-proof handover on top of Odoo Repairs',
    'version': '20.0.1.0.0',
    'category': 'Inventory/Inventory',
    'author': 'MohamedSalah-13',
    'license': 'OPL-1',
    'depends': ['repair', 'portal'],
    'data': [
        'security/repair_shop_security.xml',
        'security/ir.access.csv',
        'report/intake_receipt.xml',
        'views/repair_order_views.xml',
        'views/res_company_views.xml',
        'views/portal_templates.xml',
    ],
    'images': ['static/description/cover.png'],
    'application': True,
}
