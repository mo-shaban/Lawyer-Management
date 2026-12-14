from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestCaseInvoicing(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.groups_id |= cls.env.ref("lawyer_case_management.group_law_manager")
        cls.case = cls.env["law.case"].create({
            "title": "Invoiced case",
            "client_id": cls.partner_a.id,
            "state": "open",
            "fee_total": 1000,
            "currency_id": cls.env.company.currency_id.id,
        })

    def _invoice(self, case=None):
        action = (case or self.case).action_create_invoice()
        return self.env["account.move"].browse(action["res_id"])

    def _pay(self, invoice, amount=None):
        vals = {"amount": amount} if amount is not None else {}
        self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=invoice.ids,
        ).create(vals)._create_payments()

    def test_invoice_and_payments(self):
        invoice = self._invoice()
        invoice.invoice_line_ids.tax_ids = [(6, 0, self.tax_sale_a.ids)]
        self.assertEqual(invoice.amount_untaxed, 1000)
        self.assertEqual(invoice.law_case_id, self.case)
        self.assertEqual(self.case.fee_invoiced, 0, "draft invoices are not counted")

        invoice.action_post()
        self.assertEqual(self.case.fee_invoiced, 1000)
        self.assertEqual(self.case.fee_paid, 0)
        self.assertEqual(self.case.fee_due, 1000)

        self._pay(invoice, invoice.amount_total / 2)
        self.assertAlmostEqual(self.case.fee_paid, 500, places=2)

        self._pay(invoice)
        self.assertAlmostEqual(self.case.fee_paid, 1000, places=2, msg="tax is not counted as fees")
        self.assertAlmostEqual(self.case.fee_due, 0, places=2)

        with self.assertRaises(UserError):
            self.case.action_create_invoice()

    def test_credit_note_reduces_invoiced(self):
        invoice = self._invoice()
        invoice.action_post()
        reversal = self.env["account.move.reversal"].with_context(
            active_model="account.move", active_ids=invoice.ids,
        ).create({"journal_id": invoice.journal_id.id, "reason": "test"})
        reversal.refund_moves()
        refund = self.case.invoice_ids.filtered(lambda m: m.move_type == "out_refund")
        refund.action_post()
        self.assertEqual(self.case.fee_invoiced, 0)

    def test_manual_payments_are_kept(self):
        self.case.fee_paid_manual = 300
        self.assertEqual(self.case.fee_paid, 300)
        invoice = self._invoice()
        self.assertEqual(invoice.amount_untaxed, 700, "only the remaining fees are invoiced")
