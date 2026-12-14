from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    law_case_id = fields.Many2one(
        "law.case", string="Legal Case", index="btree_not_null",
        domain="[('client_id', 'child_of', commercial_partner_id)]",
    )
