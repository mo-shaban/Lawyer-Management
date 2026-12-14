from odoo import _, api, fields, models


class LawTask(models.Model):
    _name = "law.task"
    _description = "Case Task"
    _order = "deadline, id"

    name = fields.Char(string="Task", required=True)
    case_id = fields.Many2one("law.case", string="Case", required=True, ondelete="cascade", index=True)
    user_id = fields.Many2one("res.users", string="Assigned To", default=lambda self: self.env.user)
    deadline = fields.Date()
    state = fields.Selection(
        [("todo", "To Do"), ("in_progress", "In Progress"), ("done", "Done")],
        default="todo",
        required=True,
    )
    description = fields.Text()
    is_overdue = fields.Boolean(compute="_compute_is_overdue", search="_search_is_overdue")
    reminded = fields.Boolean(copy=False)

    @api.depends("deadline", "state")
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for task in self:
            task.is_overdue = bool(task.deadline and task.deadline < today and task.state != "done")

    def _search_is_overdue(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, bool):
            return NotImplemented
        today = fields.Date.context_today(self)
        domain = [("state", "!=", "done"), ("deadline", "<", today)]
        if (operator == "=") == value:
            return domain
        return ["!", "&", *domain]

    @api.onchange("deadline")
    def _onchange_deadline(self):
        self.reminded = False

    def action_start(self):
        self.write({"state": "in_progress"})

    def action_done(self):
        self.write({"state": "done"})

    def action_reopen(self):
        self.write({"state": "todo"})

    @api.model
    def _cron_overdue_task_reminders(self):
        """Schedule one to-do activity on the case for each newly overdue task."""
        today = fields.Date.context_today(self)
        tasks = self.search([("is_overdue", "=", True), ("reminded", "=", False)])
        for task in tasks:
            task.case_id.activity_schedule(
                act_type_xmlid="mail.mail_activity_data_todo",
                summary=_("Overdue task: %s", task.name),
                date_deadline=today,
                user_id=(task.user_id or task.case_id.lawyer_id).id or self.env.user.id,
            )
            task.reminded = True
