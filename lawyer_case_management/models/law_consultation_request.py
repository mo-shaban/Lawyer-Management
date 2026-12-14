from odoo import _, fields, models
from odoo.tools import plaintext2html

from .law_case import CASE_TYPES


class LawConsultationRequest(models.Model):
    _name = "law.consultation.request"
    _description = "Consultation Request"
    _inherit = ["mail.thread"]
    _order = "id desc"

    name = fields.Char(string="Full Name", required=True)
    phone = fields.Char(required=True)
    email = fields.Char()
    case_type = fields.Selection(CASE_TYPES, default="civil")
    message = fields.Text(string="Details")
    state = fields.Selection(
        [("new", "New"), ("contacted", "Contacted"), ("converted", "Converted to Case")],
        default="new",
        required=True,
        tracking=True,
    )
    partner_id = fields.Many2one("res.partner", string="Contact", copy=False)
    case_id = fields.Many2one("law.case", string="Case", readonly=True, copy=False)

    def action_contacted(self):
        self.write({"state": "contacted"})

    def _find_or_create_partner(self):
        """Reuse an existing contact with the same email or phone."""
        self.ensure_one()
        if self.partner_id:
            return self.partner_id
        Partner = self.env["res.partner"]
        partner = Partner
        if self.email:
            partner = Partner.search([("email", "=ilike", self.email.strip())], limit=1)
        if not partner and self.phone:
            partner = Partner.search([("phone", "=", self.phone.strip())], limit=1)
        return partner or Partner.create({
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
        })

    def action_create_case(self):
        self.ensure_one()
        partner = self._find_or_create_partner()
        case = self.env["law.case"].create({
            "title": (self.message or _("Consultation request"))[:80],
            "client_id": partner.id,
            "case_type": self.case_type or "civil",
            "description": plaintext2html(self.message) if self.message else False,
        })
        self.write({"state": "converted", "case_id": case.id, "partner_id": partner.id})
        return {
            "type": "ir.actions.act_window",
            "res_model": "law.case",
            "res_id": case.id,
            "view_mode": "form",
        }
