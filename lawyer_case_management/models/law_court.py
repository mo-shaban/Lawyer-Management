from odoo import fields, models


class LawCourt(models.Model):
    _name = "law.court"
    _description = "Court"
    _order = "name"

    name = fields.Char(required=True)
    city = fields.Char()
    court_type = fields.Selection(
        [
            ("first_instance", "First Instance"),
            ("appeal", "Appeal"),
            ("cassation", "Cassation"),
            ("commercial", "Commercial"),
            ("family", "Family"),
            ("labor", "Labor"),
            ("other", "Other"),
        ],
        default="first_instance",
    )
    active = fields.Boolean(default=True)
