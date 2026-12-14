from . import models


def pre_init_hook(env):
    """Keep the amounts that were typed by hand before invoicing was installed.

    Once this module is installed, "Paid" is computed from customer payments.
    The manual amounts move to "Paid Outside Invoices" so no history is lost.
    """
    env.cr.execute("""
        ALTER TABLE law_case ADD COLUMN IF NOT EXISTS fee_paid_manual numeric;
        UPDATE law_case SET fee_paid_manual = COALESCE(fee_paid, 0);
    """)
