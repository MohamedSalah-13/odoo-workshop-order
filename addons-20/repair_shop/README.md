# Repair Shop

وحدة تجارية لورش الصيانة على Odoo 20، مبنية فوق وحدة Repairs الأصلية.
النصوص في الكود بالإنجليزية، والترجمة العربية في `i18n/ar.po`.

## التشغيل

الأوامر من جذر المشروع في PowerShell. أول مرة فقط:

```powershell
docker compose -f docker-compose.yml -f docker-compose.odoo20.yml run --rm odoo odoo -d demo -i repair_shop --load-language=ar_001 --stop-after-init
```

ثم `docker compose -f docker-compose.yml -f docker-compose.odoo20.yml up -d` وافتح <http://localhost:8070> واختر **Repairs**.

## دورة العمل

1. **الاستلام:** الاستقبال ينشئ الطلب ويملأ تبويب Device Intake، ثم يطبع Intake Receipt.
2. **عرض السعر:** Create Quotation ثم إرساله. رمز QR على الإيصال يفتح صفحة يوافق منها العميل.
3. **الإصلاح:** الفني يؤكد الطلب ثم ينهيه من أزرار Repairs الأصلية. لا توجد حالة Under Repair في Odoo 20.
4. **التسليم:** Hand Over to Customer يسجّل من سلّم ومتى، ويجمّد الطلب.

## الأدوار

| الدور | الصلاحية |
|---|---|
| Technician | طلباته والطلبات غير المسندة. يضيف القطع، ولا يغيّر الأسعار أو الضمان بعد عرض السعر، ولا يؤكد العرض ولا يسلّم الأجهزة |
| Front Desk | كل الطلبات، وتسجيل العملاء وعروض الأسعار والتسليم |
| Manager | ما سبق، مع الحذف والتراجع عن التسليم |

مستخدم المخزون الذي ليس له دور هنا يبقى كما هو في Odoo: يرى كل الطلبات، لكنه لا يسلّم ولا يحذف.

القطعة التي يضيفها الفني بعد إنشاء عرض السعر تُضاف إليه تلقائيًا بسعرها المسجل في المنتج،
حتى لو كان العميل وافق عليه، فراجع العرض مع العميل قبل التسليم.

## ما الذي يُجمَّد بعد التسليم

بيانات الجهاز والعميل والقطع والأسعار والخصم، على السيرفر وليس في الشاشة فقط.
الملاحظات الداخلية والفواتير والدفعات تبقى متاحة. التراجع للمدير فقط ويُسجَّل في سجل الطلب.

## الاختبارات

```powershell
docker compose -f docker-compose.yml -f docker-compose.odoo20.yml run --rm odoo odoo -d test_shop -i repair_shop --test-tags /repair_shop --stop-after-init
```
