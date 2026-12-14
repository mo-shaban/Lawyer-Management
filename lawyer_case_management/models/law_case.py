from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

CASE_TYPES = [
    ("civil", "Civil"),
    ("criminal", "Criminal"),
    ("commercial", "Commercial"),
    ("family", "Family"),
    ("labor", "Labor"),
    ("administrative", "Administrative"),
]


class LawCase(models.Model):
    _name = "law.case"
    _description = "Legal Case"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"
    _rec_names_search = ["name", "title", "client_id.name"]

    name = fields.Char(
        string="Case Number", required=True, copy=False, readonly=True, default="New"
    )
    title = fields.Char(required=True, tracking=True)
    client_id = fields.Many2one("res.partner", string="Client", required=True, tracking=True)
    opposing_party = fields.Char(string="Opposing Party")
    case_type = fields.Selection(CASE_TYPES, required=True, default="civil", tracking=True)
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
        group_expand="_group_expand_states",
    )
    color = fields.Integer()
    description = fields.Html()
    active = fields.Boolean(default=True)

    hearing_ids = fields.One2many("law.hearing", "case_id", string="Hearings")
    hearing_count = fields.Integer(compute="_compute_hearing_count")
    next_hearing_date = fields.Datetime(
        compute="_compute_next_hearing_date", store=True,
        help="Earliest hearing of this case that is still scheduled.",
    )
    document_ids = fields.One2many("law.case.document", "case_id", string="Documents")
    task_ids = fields.One2many("law.task", "case_id", string="Tasks")
    open_task_count = fields.Integer(compute="_compute_open_task_count")
    deadline_ids = fields.One2many("law.case.deadline", "case_id", string="Deadlines")
    power_attorney_ids = fields.Many2many(
        "law.power.attorney", "law_case_power_attorney_rel", "case_id", "power_attorney_id",
        string="Powers of Attorney",
    )
    missing_power_attorney = fields.Boolean(
        compute="_compute_missing_power_attorney",
        help="The case is active but has no valid power of attorney.",
    )

    currency_id = fields.Many2one(
        "res.currency", required=True, default=lambda self: self.env.company.currency_id
    )
    fee_total = fields.Monetary(string="Total Fees", currency_field="currency_id", tracking=True)
    fee_paid_manual = fields.Monetary(
        string="Paid Outside Invoices", currency_field="currency_id", tracking=True,
        help="Payments received without an invoice, e.g. cash or payments before invoicing was used.",
    )
    fee_invoiced = fields.Monetary(
        string="Invoiced", compute="_compute_fee_paid", store=True, currency_field="currency_id",
        help="Untaxed amount of posted customer invoices, minus credit notes.",
    )
    fee_paid = fields.Monetary(
        string="Paid", compute="_compute_fee_paid", store=True, currency_field="currency_id", tracking=True,
        help="Paid outside invoices plus the paid part of posted invoices (untaxed).",
    )
    invoice_ids = fields.One2many(
        "account.move", "law_case_id", string="Invoices", groups="account.group_account_invoice",
    )
    invoice_count = fields.Integer(compute="_compute_invoice_count", groups="account.group_account_invoice")
    fee_due = fields.Monetary(
        string="Due", compute="_compute_fee_due", store=True, currency_field="currency_id"
    )
    expense_ids = fields.One2many("law.case.expense", "case_id", string="Expense Lines")
    expense_total = fields.Monetary(
        string="Total Expenses", compute="_compute_profit", store=True, currency_field="currency_id"
    )
    profit = fields.Monetary(
        compute="_compute_profit", store=True, currency_field="currency_id",
        help="Fees paid minus case expenses.",
    )

    @api.model
    def _group_expand_states(self, states, domain):
        return [key for key, _label in self._fields["state"].selection]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("law.case") or "New"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for case in self:
            case.display_name = f"{case.name} - {case.title}" if case.title else case.name

    @api.depends("hearing_ids")
    def _compute_hearing_count(self):
        for case in self:
            case.hearing_count = len(case.hearing_ids)

    @api.depends("hearing_ids.hearing_date", "hearing_ids.state")
    def _compute_next_hearing_date(self):
        for case in self:
            dates = case.hearing_ids.filtered(lambda h: h.state == "scheduled").mapped("hearing_date")
            case.next_hearing_date = min(dates) if dates else False

    @api.depends("task_ids.state")
    def _compute_open_task_count(self):
        for case in self:
            case.open_task_count = len(case.task_ids.filtered(lambda t: t.state != "done"))

    @api.depends("state", "power_attorney_ids.expiry_date", "power_attorney_ids.revoked")
    def _compute_missing_power_attorney(self):
        for case in self:
            case.missing_power_attorney = case.state in ("open", "pending") and not any(
                poa.status in ("valid", "expiring") for poa in case.power_attorney_ids
            )

    @api.depends("fee_total", "fee_paid")
    def _compute_fee_due(self):
        for case in self:
            case.fee_due = case.fee_total - case.fee_paid

    @api.depends("expense_ids.amount", "fee_paid")
    def _compute_profit(self):
        for case in self:
            case.expense_total = sum(case.expense_ids.mapped("amount"))
            case.profit = case.fee_paid - case.expense_total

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

    @api.constrains("fee_total", "fee_paid_manual")
    def _check_fees(self):
        for case in self:
            if case.fee_total < 0 or case.fee_paid_manual < 0:
                raise ValidationError(_("Fees cannot be negative."))
            if case.currency_id.compare_amounts(case.fee_paid_manual, case.fee_total) > 0:
                raise ValidationError(_("Paid amount cannot exceed the total fees."))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def action_open(self):
        self.write({"state": "open"})

    def action_close(self):
        self.write({"state": "closed"})

    def action_print_report(self):
        return self.env.ref("lawyer_case_management.action_report_case_summary").report_action(self)

    def _action_related(self, model, name):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": name,
            "res_model": model,
            "view_mode": "list,form",
            "domain": [("case_id", "=", self.id)],
            "context": {"default_case_id": self.id},
        }

    def action_view_hearings(self):
        action = self._action_related("law.hearing", _("Hearings"))
        action["view_mode"] = "list,calendar,form"
        return action

    def action_view_tasks(self):
        action = self._action_related("law.task", _("Tasks"))
        action["context"]["search_default_open"] = 1
        return action

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    @api.model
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

    def get_dashboard_data(self):
        """Figures for the dashboard client action.

        Every search runs as the current user, so record rules apply: a lawyer
        sees the figures of their own cases, a manager those of the firm.
        """
        now = fields.Datetime.now()
        today = fields.Date.context_today(self)
        week = today + timedelta(days=7)
        company = self.env.company
        currency = company.currency_id
        Hearing = self.env["law.hearing"]
        Deadline = self.env["law.case.deadline"]

        totals = dict.fromkeys(("fee_total", "fee_paid", "fee_due", "expense_total", "profit"), 0.0)
        groups = self._read_group(
            [("state", "!=", "draft")],
            ["currency_id"],
            [f"{fname}:sum" for fname in totals],
        )
        for case_currency, *sums in groups:
            for fname, amount in zip(totals, sums):
                totals[fname] += case_currency._convert(amount or 0.0, currency, company, today)

        by_state = dict(self._read_group([], ["state"], ["__count"]))
        state_labels = dict(self._fields["state"]._description_selection(self.env))

        hearings = Hearing.search(
            [("state", "=", "scheduled"), ("hearing_date", ">=", now)],
            order="hearing_date", limit=8,
        )
        deadlines = Deadline.search(
            [("state", "=", "open")], order="deadline_date", limit=8,
        )
        return {
            "currency_id": currency.id,
            "kpi": {
                "open_cases": by_state.get("open", 0) + by_state.get("pending", 0),
                "hearings_week": Hearing.search_count([
                    ("state", "=", "scheduled"),
                    ("hearing_date", ">=", now),
                    ("hearing_date", "<=", now + timedelta(days=7)),
                ]),
                "overdue_tasks": self.env["law.task"].search_count([("is_overdue", "=", True)]),
                "deadlines_week": Deadline.search_count([
                    ("state", "=", "open"), ("deadline_date", "<=", week),
                ]),
                "expiring_poa": self.env["law.power.attorney"].search_count([
                    ("status", "in", ["expiring", "expired"]),
                    ("case_ids.state", "in", ["open", "pending"]),
                ]),
            },
            "finance": totals,
            "states": [
                {"key": key, "label": state_labels[key], "count": by_state.get(key, 0)}
                for key, _label in self._fields["state"].selection
            ],
            "hearings": [
                {
                    "id": h.id,
                    "date": fields.Datetime.to_string(h.hearing_date),
                    "case": h.case_id.display_name,
                    "court": h.court_id.name or "",
                }
                for h in hearings
            ],
            "deadlines": [
                {
                    "id": d.id,
                    "date": fields.Date.to_string(d.deadline_date),
                    "name": d.display_name,
                    "case": d.case_id.display_name,
                    "overdue": bool(d.deadline_date and d.deadline_date < today),
                }
                for d in deadlines
            ],
        }
