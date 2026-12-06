from odoo import fields, models

CASE_TYPES = [
    ("civil", "Civil"),
    ("criminal", "Criminal"),
    ("commercial", "Commercial"),
    ("family", "Family"),
    ("labor", "Labor"),
    ("administrative", "Administrative"),
]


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
    case_id = fields.Many2one("law.case", string="Case", readonly=True, copy=False)

    def action_contacted(self):
        self.write({"state": "contacted"})

    def action_create_case(self):
        self.ensure_one()
        partner = self.env["res.partner"].create({
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
        })
        case = self.env["law.case"].create({
            "title": (self.message or "Consultation request")[:80],
            "client_id": partner.id,
            "case_type": self.case_type or "civil",
        })
        self.write({"state": "converted", "case_id": case.id})
        return {
            "type": "ir.actions.act_window",
            "res_model": "law.case",
            "res_id": case.id,
            "view_mode": "form",
        }
