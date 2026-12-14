from odoo import _, api, fields, models
from odoo.exceptions import UserError


class LawCase(models.Model):
    _inherit = "law.case"

    invoice_ids = fields.One2many(
        "account.move", "law_case_id", string="Invoices", groups="account.group_account_invoice",
    )
    invoice_count = fields.Integer(compute="_compute_invoice_count", groups="account.group_account_invoice")
    fee_paid_manual = fields.Monetary(
        string="Paid Outside Invoices", currency_field="currency_id",
        help="Payments received without an invoice, e.g. before invoicing was used.",
    )
    fee_invoiced = fields.Monetary(
        string="Invoiced", compute="_compute_fee_paid", store=True, currency_field="currency_id",
        help="Untaxed amount of posted customer invoices, minus credit notes.",
    )
    fee_paid = fields.Monetary(
        compute="_compute_fee_paid", store=True, readonly=True,
        help="Paid outside invoices plus the paid part of posted invoices (untaxed).",
    )

    @api.depends("invoice_ids")
    def _compute_invoice_count(self):
        for case in self:
            case.invoice_count = len(case.invoice_ids)

    @api.depends(
        "fee_paid_manual",
        "invoice_ids.state",
        "invoice_ids.move_type",
        "invoice_ids.amount_untaxed",
        "invoice_ids.amount_total",
        "invoice_ids.amount_residual",
        "invoice_ids.currency_id",
    )
    def _compute_fee_paid(self):
        today = fields.Date.context_today(self)
        for case in self:
            invoiced = paid = 0.0
            moves = case.sudo().invoice_ids.filtered(
                lambda m: m.state == "posted" and m.move_type in ("out_invoice", "out_refund")
            )
            for move in moves:
                sign = -1 if move.move_type == "out_refund" else 1
                untaxed = move.amount_untaxed
                ratio = (move.amount_total - move.amount_residual) / move.amount_total if move.amount_total else 0.0
                if move.currency_id != case.currency_id:
                    untaxed = move.currency_id._convert(
                        untaxed, case.currency_id, move.company_id, move.invoice_date or today
                    )
                invoiced += sign * untaxed
                paid += sign * untaxed * ratio
            case.fee_invoiced = invoiced
            case.fee_paid = (case.fee_paid_manual or 0.0) + paid

    def _prepare_invoice_values(self, amount):
        self.ensure_one()
        return {
            "move_type": "out_invoice",
            "partner_id": self.client_id.id,
            "currency_id": self.currency_id.id,
            "law_case_id": self.id,
            "invoice_origin": self.name,
            "invoice_line_ids": [(0, 0, {
                "name": _("Legal fees - %s", self.display_name),
                "quantity": 1,
                "price_unit": amount,
            })],
        }

    def action_create_invoice(self):
        """Create a draft invoice for the fees that are not invoiced yet."""
        self.ensure_one()
        amount = self.fee_total - self.fee_invoiced - (self.fee_paid_manual or 0.0)
        draft = self.invoice_ids.filtered(lambda m: m.state == "draft" and m.move_type == "out_invoice")
        amount -= sum(draft.mapped("amount_untaxed"))
        if self.currency_id.compare_amounts(amount, 0) <= 0:
            raise UserError(_("All the fees of this case are already invoiced."))
        invoice = self.env["account.move"].create(self._prepare_invoice_values(amount))
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": invoice.id,
            "view_mode": "form",
        }

    def action_view_invoices(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("account.action_move_out_invoice_type")
        action["domain"] = [("law_case_id", "=", self.id)]
        action["context"] = {
            "default_move_type": "out_invoice",
            "default_partner_id": self.client_id.id,
            "default_law_case_id": self.id,
            "default_currency_id": self.currency_id.id,
        }
        return action
