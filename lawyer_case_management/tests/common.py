from datetime import timedelta

from odoo import fields
from odoo.tests.common import TransactionCase, new_test_user


class LawCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True, mail_create_nolog=True))
        cls.lawyer_a = new_test_user(cls.env, "law_a", groups="lawyer_case_management.group_law_lawyer")
        cls.lawyer_b = new_test_user(cls.env, "law_b", groups="lawyer_case_management.group_law_lawyer")
        cls.manager = new_test_user(cls.env, "law_mgr", groups="lawyer_case_management.group_law_manager")
        cls.client = cls.env["res.partner"].create({"name": "Client X", "email": "client.x@example.com"})
        cls.court = cls.env["law.court"].create({"name": "Test Court"})
        cls.case_a = cls._make_case(cls.lawyer_a, "Case of A")
        cls.case_b = cls._make_case(cls.lawyer_b, "Case of B")

    @classmethod
    def _make_case(cls, lawyer, title, **vals):
        return cls.env["law.case"].create({
            "title": title,
            "client_id": cls.client.id,
            "court_id": cls.court.id,
            "lawyer_id": lawyer.id,
            "state": "open",
            **vals,
        })

    @staticmethod
    def in_days(days):
        return fields.Datetime.now() + timedelta(days=days)
