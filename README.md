# Lawyer Case Management for Odoo 18

Free law firm management for Odoo 18 Community and Enterprise, in English and Arabic.

| Module | Description |
| --- | --- |
| [`lawyer_case_management`](lawyer_case_management) | Cases, hearings, legal deadlines, powers of attorney, tasks, documents, fees, dashboard, website form, client portal and mobile app |
| [`lawyer_case_management_account`](lawyer_case_management_account) | Fee invoicing; paid amounts computed from customer payments (needs Invoicing) |

![Dashboard](lawyer_case_management/static/description/screenshot_dashboard.png)

## Install

1. Copy both folders into your addons path.
2. Update the apps list and install **Lawyer Case Management**.
   The invoicing module installs automatically when Invoicing is installed.

## Tests

```
odoo-bin -d <db> -i lawyer_case_management,lawyer_case_management_account \
    --test-tags /lawyer_case_management,/lawyer_case_management_account --stop-after-init
```

License: LGPL-3
