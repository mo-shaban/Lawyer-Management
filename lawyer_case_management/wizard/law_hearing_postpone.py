from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_datetime


class LawHearingPostponeWizard(models.TransientModel):
    _name = "law.hearing.postpone.wizard"
    _description = "Postpone Hearing"

    hearing_id = fields.Many2one("law.hearing", required=True, ondelete="cascade")
    client_id = fields.Many2one(related="hearing_id.client_id")
    new_date = fields.Datetime(string="Next Hearing Date", required=True)
    reason = fields.Text(string="Reason", required=True)
    notify_client = fields.Boolean(
        string="Email the client", compute="_compute_notify_client", store=True, readonly=False,
    )

    @api.depends("client_id")
    def _compute_notify_client(self):
        for wizard in self:
            wizard.notify_client = bool(wizard.client_id.email)

    def action_confirm(self):
        self.ensure_one()
        hearing = self.hearing_id
        if hearing.state != "scheduled":
            raise UserError(_("Only scheduled hearings can be postponed."))
        if self.new_date <= hearing.hearing_date:
            raise UserError(_("The next hearing must be after the postponed one."))

        next_hearing = hearing.copy({
            "hearing_date": self.new_date,
            "state": "scheduled",
            "outcome": False,
            "previous_hearing_id": hearing.id,
        })
        hearing.write({
            "state": "postponed",
            "postpone_reason": self.reason,
            "next_hearing_id": next_hearing.id,
        })
        hearing.case_id.message_post(
            body=_(
                "Hearing postponed to %(date)s. Reason: %(reason)s",
                date=format_datetime(self.env, self.new_date),
                reason=self.reason,
            ),
        )
        if self.notify_client and self.client_id.email:
            next_hearing.message_post_with_source(
                "lawyer_case_management.mail_template_hearing_postponed",
                message_type="comment",
                subtype_xmlid="mail.mt_comment",
            )
        return {
            "type": "ir.actions.act_window",
            "res_model": "law.hearing",
            "res_id": next_hearing.id,
            "view_mode": "form",
        }
