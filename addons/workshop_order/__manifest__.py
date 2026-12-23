# بطاقة تعريف الـ Module: أودو يقرأ هذا الملف أولًا ليعرف الاسم والاعتماديات وملفات البيانات.
{
    'name': 'طلبات الورشة',
    'summary': 'مثال تعليمي: استلام الأجهزة وصيانتها وتسليمها',
    'version': '1.0.0',
    'category': 'Services',
    'license': 'LGPL-3',
    # الوحدات التي يجب تثبيتها قبلنا: mail لسجل المتابعة، و contacts لشاشة العملاء.
    'depends': ['mail', 'contacts'],
    # الترتيب مهم: الصلاحيات، ثم البيانات، ثم التقرير، ثم الشاشات.
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'report/workshop_order_report.xml',
        'views/workshop_order_views.xml',
        'views/res_partner_views.xml',
    ],
    'application': True,
}
