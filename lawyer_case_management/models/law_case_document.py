from odoo import fields, models


class LawCaseDocument(models.Model):
    _name = "law.case.document"
    _description = "Case Document"
    _order = "document_date desc, id desc"

    case_id = fields.Many2one("law.case", string="Case", required=True, ondelete="cascade", index=True)
    name = fields.Char(required=True)
    document_type = fields.Selection(
        [
            ("contract", "Contract"),
            ("pleading", "Pleading"),
            ("evidence", "Evidence"),
            ("judgment", "Judgment"),
            ("correspondence", "Correspondence"),
            ("other", "Other"),
        ],
        default="other",
        required=True,
    )
    document_date = fields.Date(default=fields.Date.context_today)
    attachment = fields.Binary(attachment=True)
    attachment_name = fields.Char()
    share_with_client = fields.Boolean(
        help="Show this document to the client in their portal and let them download it.",
    )
