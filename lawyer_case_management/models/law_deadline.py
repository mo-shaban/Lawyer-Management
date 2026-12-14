from datetime import timedelta

from odoo import _, api, fields, models

REMINDER_DAYS = 3


class LawDeadlineType(models.Model):
    _name = "law.deadline.type"
    _description = "Legal Deadline Type"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    default_days = fields.Integer(
        string="Period (days)",
        help="Number of days from the start date (judgment or notification) to the deadline. "
             "Check it against the law of your country.",
    )
    active = fields.Boolean(default=True)


class LawCaseDeadline(models.Model):
    _name = "law.case.deadline"
    _description = "Case Deadline"
    _order = "deadline_date, id"

    case_id = fields.Many2one("law.case", string="Case", required=True, ondelete="cascade", index=True)
    type_id = fields.Many2one("law.deadline.type", string="Type", required=True)
    name = fields.Char(string="Description")
    start_date = fields.Date(
        default=fields.Date.context_today,
        help="Date the period starts from, e.g. judgment or notification date.",
    )
    deadline_date = fields.Date(
        string="Deadline", compute="_compute_deadline_date", store=True, readonly=False, required=True,
        precompute=True,
    )
    user_id = fields.Many2one(
        "res.users", string="Responsible", compute="_compute_user_id", store=True, readonly=False,
        precompute=True,
    )
    state = fields.Selection(
        [("open", "Open"), ("done", "Done"), ("cancelled", "Cancelled")],
        default="open",
        required=True,
    )
    days_left = fields.Integer(compute="_compute_days_left")
    is_overdue = fields.Boolean(compute="_compute_days_left", search="_search_is_overdue")
    reminder_sent = fields.Boolean(copy=False)

    @api.depends("type_id", "name")
    def _compute_display_name(self):
        for deadline in self:
            deadline.display_name = deadline.name or deadline.type_id.name or ""

    @api.depends("type_id", "start_date")
    def _compute_deadline_date(self):
        for deadline in self:
            if deadline.start_date and deadline.type_id:
                deadline.deadline_date = deadline.start_date + timedelta(days=deadline.type_id.default_days)
            elif not deadline.deadline_date:
                deadline.deadline_date = deadline.start_date or fields.Date.context_today(self)

    @api.depends("case_id")
    def _compute_user_id(self):
        for deadline in self:
            if not deadline.user_id:
                deadline.user_id = deadline.case_id.lawyer_id or self.env.user

    @api.depends("deadline_date", "state")
    def _compute_days_left(self):
        today = fields.Date.context_today(self)
        for deadline in self:
            deadline.days_left = (deadline.deadline_date - today).days if deadline.deadline_date else 0
            deadline.is_overdue = deadline.state == "open" and deadline.days_left < 0

    def _search_is_overdue(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, bool):
            return NotImplemented
        domain = [("state", "=", "open"), ("deadline_date", "<", fields.Date.context_today(self))]
        if (operator == "=") == value:
            return domain
        return ["!", "&", *domain]

    @api.onchange("deadline_date")
    def _onchange_deadline_date(self):
        self.reminder_sent = False

    def action_done(self):
        self.write({"state": "done"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_reopen(self):
        self.write({"state": "open"})

    @api.model
    def _cron_deadline_reminders(self):
        """Schedule one activity on the case a few days before each open deadline."""
        limit = fields.Date.context_today(self) + timedelta(days=REMINDER_DAYS)
        deadlines = self.search([
            ("state", "=", "open"),
            ("reminder_sent", "=", False),
            ("deadline_date", "<=", limit),
        ])
        for deadline in deadlines:
            deadline.case_id.activity_schedule(
                act_type_xmlid="mail.mail_activity_data_todo",
                summary=_("Deadline: %(name)s (%(case)s)", name=deadline.display_name, case=deadline.case_id.name),
                date_deadline=deadline.deadline_date,
                user_id=(deadline.user_id or deadline.case_id.lawyer_id).id or self.env.user.id,
            )
            deadline.reminder_sent = True
