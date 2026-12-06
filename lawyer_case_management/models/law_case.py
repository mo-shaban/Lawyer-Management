from odoo import api, fields, models
from odoo.exceptions import ValidationError


class LawCase(models.Model):
    _name = "law.case"
    _description = "Legal Case"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    name = fields.Char(
        string="Case Number", required=True, copy=False, readonly=True, default="New"
    )
    title = fields.Char(required=True, tracking=True)
    client_id = fields.Many2one("res.partner", string="Client", required=True, tracking=True)
    opposing_party = fields.Char(string="Opposing Party")
    case_type = fields.Selection(
        [
            ("civil", "Civil"),
            ("criminal", "Criminal"),
            ("commercial", "Commercial"),
            ("family", "Family"),
            ("labor", "Labor"),
            ("administrative", "Administrative"),
        ],
        required=True,
        default="civil",
        tracking=True,
    )
    court_id = fields.Many2one("law.court", string="Court", tracking=True)
    lawyer_id = fields.Many2one(
        "res.users", string="Responsible Lawyer", default=lambda self: self.env.user, tracking=True
    )
    filing_date = fields.Date(default=fields.Date.context_today)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("open", "Open"),
            ("pending", "Pending Judgment"),
            ("won", "Won"),
            ("lost", "Lost"),
            ("closed", "Closed"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    description = fields.Html()
    hearing_ids = fields.One2many("law.hearing", "case_id", string="Hearings")
    document_ids = fields.One2many("law.case.document", "case_id", string="Documents")
    hearing_count = fields.Integer(compute="_compute_hearing_count")

    currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )
    fee_total = fields.Monetary(string="Total Fees", currency_field="currency_id")
    fee_paid = fields.Monetary(string="Paid", currency_field="currency_id")
    fee_due = fields.Monetary(
        string="Due", compute="_compute_fee_due", store=True, currency_field="currency_id"
    )
    expense_ids = fields.One2many("law.case.expense", "case_id", string="Expenses")
    expense_total = fields.Monetary(
        string="Expenses", compute="_compute_profit", store=True, currency_field="currency_id"
    )
    profit = fields.Monetary(
        string="Profit", compute="_compute_profit", store=True, currency_field="currency_id",
        help="Fees paid minus case expenses.",
    )
    task_ids = fields.One2many("law.task", "case_id", string="Tasks")
    active = fields.Boolean(default=True)

    @api.depends("expense_ids.amount", "fee_paid")
    def _compute_profit(self):
        for case in self:
            case.expense_total = sum(case.expense_ids.mapped("amount"))
            case.profit = case.fee_paid - case.expense_total

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("law.case") or "New"
        return super().create(vals_list)

    @api.depends("hearing_ids")
    def _compute_hearing_count(self):
        for case in self:
            case.hearing_count = len(case.hearing_ids)

    @api.depends("fee_total", "fee_paid")
    def _compute_fee_due(self):
        for case in self:
            case.fee_due = case.fee_total - case.fee_paid

    @api.constrains("fee_total", "fee_paid")
    def _check_fees(self):
        for case in self:
            if case.fee_total < 0 or case.fee_paid < 0:
                raise ValidationError("Fees cannot be negative.")
            if case.fee_paid > case.fee_total:
                raise ValidationError("Paid amount cannot exceed the total fees.")

    def action_open(self):
        self.write({"state": "open"})

    def action_close(self):
        self.write({"state": "closed"})

    def action_print_report(self):
        return self.env.ref("lawyer_case_management.action_report_case_summary").report_action(self)

    def action_view_hearings(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Hearings",
            "res_model": "law.hearing",
            "view_mode": "list,form",
            "domain": [("case_id", "=", self.id)],
            "context": {"default_case_id": self.id},
        }
