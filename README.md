# Lawyer Case Management for Odoo 18

Free law firm management for Odoo 18 Community and Enterprise, in English and Arabic.

[`lawyer_case_management`](lawyer_case_management): cases, hearings and postponements,
legal deadlines, powers of attorney, tasks, documents, fee invoicing, dashboard,
website request form, client portal and mobile app for lawyers.

![Dashboard](lawyer_case_management/static/description/screenshot_dashboard.png)

## Install

1. Copy the `lawyer_case_management` folder into your addons path.
2. Update the apps list and install **Lawyer Case Management**.
   Odoo installs Website and Invoicing with it.

## Tests

```
odoo-bin -d <db> -i lawyer_case_management --test-tags /lawyer_case_management --stop-after-init
```

License: LGPL-3
