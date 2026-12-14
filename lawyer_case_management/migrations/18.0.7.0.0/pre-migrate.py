"""Invoicing is now part of this module.

* "Paid" becomes computed from invoices: amounts typed by hand move to
  "Paid Outside Invoices" so no history is lost.
* If the former add-on lawyer_case_management_account was installed, its
  fields and views are taken over and the add-on is marked uninstalled.
"""

ADDON = "lawyer_case_management_account"


def migrate(cr, version):
    cr.execute("SELECT 1 FROM ir_module_module WHERE name = %s AND state IN ('installed', 'to upgrade')", [ADDON])
    addon_installed = bool(cr.fetchone())

    if addon_installed:
        # fee_paid_manual already holds the manual amounts.
        # Its views are recreated by this module: drop the old copies.
        cr.execute("""
            DELETE FROM ir_ui_view WHERE id IN (
                SELECT res_id FROM ir_model_data WHERE module = %s AND model = 'ir.ui.view')
        """, [ADDON])
        cr.execute("DELETE FROM ir_model_data WHERE module = %s AND model = 'ir.ui.view'", [ADDON])
        # Fields and other records now belong to this module.
        cr.execute("""
            UPDATE ir_model_data d SET module = 'lawyer_case_management'
             WHERE d.module = %s AND NOT EXISTS (
                SELECT 1 FROM ir_model_data o WHERE o.module = 'lawyer_case_management' AND o.name = d.name)
        """, [ADDON])
        cr.execute("DELETE FROM ir_model_data WHERE module = %s", [ADDON])
        cr.execute("UPDATE ir_module_module SET state = 'uninstalled', latest_version = NULL WHERE name = %s", [ADDON])
    else:
        cr.execute("ALTER TABLE law_case ADD COLUMN IF NOT EXISTS fee_paid_manual numeric")
        cr.execute("UPDATE law_case SET fee_paid_manual = COALESCE(fee_paid, 0)")
