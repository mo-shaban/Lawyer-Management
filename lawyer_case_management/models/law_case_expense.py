from odoo import fields, models


class LawCaseExpense(models.Model):
    _name = "law.case.expense"
    _description = "Case Expense"
    _order = "date desc, id desc"

    case_id = fields.Many2one("law.case", string="Case", required=True, ondelete="cascade")
    date = fields.Date(default=fields.Date.context_today, required=True)
    name = fields.Char(string="Description", required=True)
    category = fields.Selection(
        [
            ("court_fees", "Court Fees"),
            ("travel", "Travel"),
            ("notary", "Notary"),
            ("other", "Other"),
        ],
        default="other",
        required=True,
    )
    currency_id = fields.Many2one(related="case_id.currency_id", store=True, readonly=True)
    amount = fields.Monetary(currency_field="currency_id", required=True)
