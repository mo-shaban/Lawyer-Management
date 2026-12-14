from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.osv import expression

EXPIRY_WARNING_DAYS = 30


class LawPowerAttorney(models.Model):
    _name = "law.power.attorney"
    _description = "Power of Attorney"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "expiry_date, id desc"

    name = fields.Char(string="Number", required=True, tracking=True)
    client_id = fields.Many2one("res.partner", string="Client", required=True, tracking=True, index=True)
    attorney_type = fields.Selection(
        [
            ("general", "General"),
            ("litigation", "Litigation"),
            ("special", "Special"),
            ("other", "Other"),
        ],
        string="Type",
        default="litigation",
        required=True,
    )
    issue_date = fields.Date(default=fields.Date.context_today, tracking=True)
    expiry_date = fields.Date(tracking=True, help="Leave empty if it does not expire.")
    notary_office = fields.Char(help="Notary or authority that issued it.")
    lawyer_ids = fields.Many2many(
        "res.users", string="Authorized Lawyers", default=lambda self: self.env.user,
    )
    case_ids = fields.Many2many(
        "law.case", "law_case_power_attorney_rel", "power_attorney_id", "case_id", string="Cases",
    )
    revoked = fields.Boolean(tracking=True)
    status = fields.Selection(
        [
            ("valid", "Valid"),
            ("expiring", "Expiring Soon"),
            ("expired", "Expired"),
            ("revoked", "Revoked"),
        ],
        compute="_compute_status",
        search="_search_status",
    )
    attachment = fields.Binary(attachment=True)
    attachment_name = fields.Char()
    notes = fields.Text()
    expiry_reminder_sent = fields.Boolean(copy=False)
    active = fields.Boolean(default=True)

    @api.constrains("issue_date", "expiry_date")
    def _check_dates(self):
        for poa in self:
            if poa.issue_date and poa.expiry_date and poa.expiry_date < poa.issue_date:
                raise ValidationError(_("The expiry date cannot be before the issue date."))

    @api.depends("revoked", "expiry_date")
    def _compute_status(self):
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=EXPIRY_WARNING_DAYS)
        for poa in self:
            if poa.revoked:
                poa.status = "revoked"
            elif poa.expiry_date and poa.expiry_date < today:
                poa.status = "expired"
            elif poa.expiry_date and poa.expiry_date <= soon:
                poa.status = "expiring"
            else:
                poa.status = "valid"

    def _search_status(self, operator, value):
        if operator not in ("=", "!=", "in", "not in"):
            return NotImplemented
        values = {value} if isinstance(value, str) else set(value)
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=EXPIRY_WARNING_DAYS)
        not_revoked = [("revoked", "=", False)]
        domains = {
            "revoked": [("revoked", "=", True)],
            "expired": [*not_revoked, ("expiry_date", "<", today)],
            "expiring": [*not_revoked, ("expiry_date", ">=", today), ("expiry_date", "<=", soon)],
            "valid": [*not_revoked, "|", ("expiry_date", "=", False), ("expiry_date", ">", soon)],
        }
        domain = expression.OR([domains[v] for v in values if v in domains]) or expression.FALSE_DOMAIN
        if operator in ("!=", "not in"):
            domain = ["!", *expression.normalize_domain(domain)]
        return domain

    @api.onchange("expiry_date")
    def _onchange_expiry_date(self):
        self.expiry_reminder_sent = False

    @api.onchange("client_id")
    def _onchange_client_id(self):
        if self.client_id:
            self.case_ids = self.case_ids.filtered(
                lambda c: c.client_id.commercial_partner_id == self.client_id.commercial_partner_id
            )

    @api.model
    def _cron_expiry_reminders(self):
        """Warn the lawyers once when a power of attorney used in an active case is about to expire."""
        poas = self.search([
            ("status", "=", "expiring"),
            ("expiry_reminder_sent", "=", False),
            ("case_ids.state", "in", ["draft", "open", "pending"]),
        ])
        for poa in poas:
            user = (poa.lawyer_ids or poa.case_ids.lawyer_id)[:1] or self.env.user
            poa.activity_schedule(
                act_type_xmlid="mail.mail_activity_data_todo",
                summary=_("Power of attorney %s expires soon", poa.name),
                date_deadline=poa.expiry_date,
                user_id=user.id,
            )
            poa.expiry_reminder_sent = True
