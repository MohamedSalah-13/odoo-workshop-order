# طلبات الورشة: مثال Module بسيط على أودو

ورشة صيانة تستلم جهازًا من عميل، تسجّل العطل، تضيف القطع والأجور، ثم تسلّم الجهاز وتطبع إيصالًا.

الأوامر التالية تُنفَّذ من هذا المجلد في PowerShell، وتحتاج Docker فقط.
جُرّب على Odoo 18. لم يُجرَّب على Odoo 19 بعد.

## التشغيل

أول مرة فقط، لإنشاء قاعدة البيانات وتثبيت الـ Module مع اللغة العربية:

```powershell
docker compose run --rm odoo odoo -d demo -i workshop_order --load-language=ar_001 --stop-after-init
```

ثم في كل مرة:

```powershell
docker compose up -d
```

افتح <http://localhost:8069> وادخل بالمستخدم `admin` وكلمة المرور `admin`، ثم اختر **الورشة** من القائمة.
لتحويل الواجهة إلى العربية: اضغط اسمك أعلى الشاشة، ثم Preferences، ثم Language.

للإيقاف:

```powershell
docker compose down
```

## بعد تعديل الكود

```powershell
docker compose run --rm odoo odoo -d demo -u workshop_order --stop-after-init
```

```powershell
docker compose restart odoo
```

## تشغيل الاختبارات

```powershell
docker compose run --rm odoo odoo -d test -i workshop_order --test-tags /workshop_order --stop-after-init
```

## اقرأ الملفات بهذا الترتيب

| الملف | ماذا تتعلم منه |
|---|---|
| `__manifest__.py` | تعريف الـ Module واعتمادياته |
| `models/workshop_order.py` | الجداول والعلاقات والحقول المحسوبة والأزرار |
| `security/ir.model.access.csv` | من يقرأ ويعدّل ويحذف. بدونه لا يرى الموظف شيئًا |
| `views/workshop_order_views.xml` | القائمة والنموذج والبحث |
| `models/res_partner.py` و `views/res_partner_views.xml` | **الوراثة**: تعديل شاشة العميل الأصلية دون لمس كودها |
| `report/workshop_order_report.xml` | الطباعة PDF |
| `tests/test_workshop_order.py` | الاختبارات |

## مقابل كل فكرة في Java

| أودو | Java |
|---|---|
| `models.Model` | `@Entity` |
| `Many2one` / `One2many` | `@ManyToOne` / `@OneToMany` |
| `self.env['workshop.order'].search([...])` | Repository |
| `@api.constrains` | Bean Validation |
| `@api.depends` | لا مقابل مباشر: حقل يُعاد حسابه تلقائيًا |

## تمارين للتطوير

1. أضف حقل "رقم الهاتف" يظهر من بيانات العميل (`related='partner_id.phone'`).
2. أضف حقل "الأولوية" ولوّن الطلبات العاجلة في القائمة.
3. أضف شاشة Kanban مقسمة حسب الحالة.
4. أضف صلاحيتين: "فني" يرى طلباته فقط، و"مدير" يرى الكل.
5. أنشئ فاتورة من الطلب باستخدام وحدة `account`.

> النصوص هنا عربية مباشرة للتبسيط. في المشاريع التي تُباع تُكتب بالإنجليزية وتوضع الترجمة في `i18n/ar.po`.
