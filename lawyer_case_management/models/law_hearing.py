from datetime import timedelta

from odoo import _, api, fields, models
from odoo.tools.misc import format_datetime


class LawHearing(models.Model):
    _name = "law.hearing"
    _description = "Court Hearing"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "hearing_date"

    case_id = fields.Many2one(
        "law.case", string="Case", required=True, ondelete="cascade", index=True, tracking=True
    )
    client_id = fields.Many2one(related="case_id.client_id", store=True, readonly=True)
    court_id = fields.Many2one(related="case_id.court_id", store=True, readonly=True)
    lawyer_id = fields.Many2one(related="case_id.lawyer_id", store=True, readonly=True)
    hearing_date = fields.Datetime(string="Date and Time", required=True, tracking=True)
    duration = fields.Float(default=1.0, help="Expected duration, in hours.")
    state = fields.Selection(
        [
            ("scheduled", "Scheduled"),
            ("done", "Done"),
            ("postponed", "Postponed"),
            ("cancelled", "Cancelled"),
        ],
        default="scheduled",
        required=True,
        tracking=True,
    )
    outcome = fields.Text(string="Outcome / Decision")
    notes = fields.Text()
    postpone_reason = fields.Text(string="Postponement Reason", readonly=True, copy=False)
    previous_hearing_id = fields.Many2one(
        "law.hearing", string="Postponed From", readonly=True, copy=False, index="btree_not_null"
    )
    next_hearing_id = fields.Many2one(
        "law.hearing", string="Postponed To", readonly=True, copy=False
    )
    reminder_sent = fields.Boolean(copy=False)

    @api.depends("case_id", "hearing_date")
    def _compute_display_name(self):
        for hearing in self:
            date = format_datetime(self.env, hearing.hearing_date, dt_format="short") if hearing.hearing_date else ""
            hearing.display_name = " - ".join(filter(None, [hearing.case_id.name, date]))

    @api.onchange("hearing_date")
    def _onchange_hearing_date(self):
        self.reminder_sent = False

    def action_done(self):
        self.write({"state": "done"})

    def action_postpone(self):
        """Open the wizard that records the reason and schedules the next hearing."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Postpone Hearing"),
            "res_model": "law.hearing.postpone.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_hearing_id": self.id},
        }

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_reschedule(self):
        self.write({"state": "scheduled"})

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
            lawyer = hearing.case_id.lawyer_id
            when = format_datetime(
                hearing.with_context(lang=lawyer.lang).env, hearing.hearing_date, tz=lawyer.tz
            )
            hearing.case_id.activity_schedule(
                act_type_xmlid="mail.mail_activity_data_todo",
                summary=_("Court hearing: %s", hearing.case_id.name),
                note=_("Hearing at %(date)s, %(court)s", date=when, court=hearing.court_id.name or ""),
                date_deadline=fields.Date.to_date(hearing.hearing_date),
                user_id=lawyer.id or self.env.user.id,
            )
            hearing.reminder_sent = True
