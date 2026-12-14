======================
Lawyer Case Management
======================

Case management for law firms on Odoo 18, in English and Arabic.

Features
========

* **Cases**: automatic numbering, client, opposing party, court, responsible lawyer;
  list, kanban, pivot and graph views; chatter, activities and a PDF case summary.
* **Hearings**: calendar view, outcome tracking, reminder 24 hours before.
  *Postpone* asks for the reason and the next date, creates the next hearing and
  can email the client.
* **Legal deadlines**: appeal, cassation, objection, memorandum... The deadline is
  computed from the start date (judgment or notification) and the period of the
  deadline type. Reminder 3 days before.
* **Powers of attorney**: number, type, notary office, issue and expiry dates,
  scan, linked cases. Warning on cases without a valid power of attorney and a
  reminder 30 days before expiry.
* **Tasks**, **documents** and **expenses** per case; fees, due amount and profit.
* **Dashboard** with the figures of the week, fees and upcoming hearings/deadlines.
* **Website**: law firm page at ``/law-firm`` and consultation form at
  ``/law-firm/request``. The website homepage is not modified.
* **Client portal** at ``/my/cases``: cases, hearings, fees, and download of the
  documents marked *Share with client*.
* **Mobile app (PWA)** for lawyers at ``/law/app``, in Arabic and English.

Invoicing
=========

Included in the module (Odoo's free *Invoicing* app is installed with it):

* **Create Invoice** on a case drafts a customer invoice for the fees not invoiced yet.
* *Invoiced* and *Paid* are computed from posted invoices, credit notes and
  payments, untaxed, so VAT is never counted as fees.
* Cash or older payments go in *Paid Outside Invoices*.
* Invoices smart button on the case; *Legal Case* field and filter on invoices.

Configuration
=============

#. Give users the *Lawyer* or *Manager* role (Settings > Users > Lawyer Case Management).
#. Add courts and check the deadline periods in Law Firm > Configuration.
   The default periods are only a starting point; check them against your law.
#. Optionally add ``/law-firm`` to the website menu.

Access rights
=============

* *Lawyer*: only the cases they are responsible for, and the hearings, deadlines,
  tasks, documents and expenses of those cases.
* *Manager*: everything, plus configuration and consultation requests.
* Portal users: only their own cases, read-only, through ``/my/cases``.

Changelog
=========

18.0.7.0.0
----------

* The invoicing add-on ``lawyer_case_management_account`` is merged into this
  module, which now depends on Invoicing. Upgrading keeps the paid amounts:
  hand-typed amounts move to *Paid Outside Invoices*, and databases that had
  the add-on installed are taken over automatically.
* Hearing dates without seconds in the portal and the case report.

18.0.6.0.0
----------

* New: legal deadlines, powers of attorney, hearing postponement wizard with
  client email, dashboard, kanban/calendar/pivot/graph views, expense analysis,
  demo data, tests.
* New: separate invoicing module.
* Security: documents, expenses and tasks are now limited to the lawyer's own
  cases, and managers see all of them; administrators get the Manager role.
* Website: the landing page moved from the homepage to ``/law-firm``.
* Portal: clients only see documents shared with them, and can download them.
* Arabic and English: no more hard-coded text in the portal, report and mobile app.

License
=======

LGPL-3
