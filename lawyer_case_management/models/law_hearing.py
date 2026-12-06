from datetime import timedelta

from odoo import _, api, fields, models


class LawHearing(models.Model):
    _name = "law.hearing"
    _description = "Court Hearing"
    _order = "hearing_date"

    case_id = fields.Many2one("law.case", string="Case", required=True, ondelete="cascade")
    client_id = fields.Many2one(related="case_id.client_id", store=True, readonly=True)
    court_id = fields.Many2one(related="case_id.court_id", store=True, readonly=True)
    lawyer_id = fields.Many2one(related="case_id.lawyer_id", store=True, readonly=True)
    hearing_date = fields.Datetime(string="Date and Time", required=True)
    state = fields.Selection(
        [
            ("scheduled", "Scheduled"),
            ("done", "Done"),
            ("postponed", "Postponed"),
            ("cancelled", "Cancelled"),
        ],
        default="scheduled",
        required=True,
    )
    outcome = fields.Text(string="Outcome / Decision")
    notes = fields.Text()
    reminder_sent = fields.Boolean(copy=False)

    def action_done(self):
        self.write({"state": "done"})

    def action_postpone(self):
        self.write({"state": "postponed"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    @api.model
    def _cron_hearing_reminders(self):
        """Create a to-do activity on the case for hearings in the next 24 hours."""
        now = fields.Datetime.now()
        hearings = self.search(
            [
                ("state", "=", "scheduled"),
                ("reminder_sent", "=", False),
                ("hearing_date", ">=", now),
                ("hearing_date", "<=", now + timedelta(days=1)),
            ]
        )
        for hearing in hearings:
            hearing.case_id.activity_schedule(
                act_type_xmlid="mail.mail_activity_data_todo",
                summary=_("Court hearing: %s", hearing.case_id.name),
                note=_("Hearing at %s", hearing.hearing_date),
                date_deadline=fields.Date.to_date(hearing.hearing_date),
                user_id=hearing.case_id.lawyer_id.id or self.env.user.id,
            )
            hearing.reminder_sent = True
