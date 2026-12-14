from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import LawCommon


@tagged("post_install", "-at_install")
class TestSecurity(LawCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for case in (cls.case_a, cls.case_b):
            case.write({
                "document_ids": [(0, 0, {"name": f"Doc {case.title}"})],
                "expense_ids": [(0, 0, {"name": "Fee", "amount": 10})],
                "task_ids": [(0, 0, {"name": "Task"})],
                "deadline_ids": [(0, 0, {"type_id": cls.env.ref("lawyer_case_management.deadline_type_appeal").id})],
                "hearing_ids": [(0, 0, {"hearing_date": cls.in_days(2)})],
            })

    def _visible(self, user, model):
        return self.env[model].with_user(user).search([])

    def test_lawyer_sees_only_own_records(self):
        for model in ("law.case.document", "law.case.expense", "law.task", "law.case.deadline", "law.hearing"):
            records = self._visible(self.lawyer_a, model)
            self.assertTrue(records, model)
            self.assertEqual(records.case_id, self.case_a, model)
        self.assertEqual(self._visible(self.lawyer_a, "law.case"), self.case_a)

    def test_lawyer_cannot_read_other_document(self):
        doc_b = self.case_b.document_ids
        with self.assertRaises(AccessError):
            doc_b.with_user(self.lawyer_a).read(["name"])

    def test_manager_sees_everything(self):
        for model in ("law.case", "law.case.document", "law.case.expense", "law.task", "law.case.deadline", "law.hearing"):
            records = self._visible(self.manager, model)
            self.assertIn(self.case_b, records.mapped("case_id") if model != "law.case" else records, model)

    def test_power_attorney_visibility(self):
        poa = self.env["law.power.attorney"].create({
            "name": "POA-1", "client_id": self.client.id,
            "lawyer_ids": [(6, 0, self.manager.ids)], "case_ids": [(6, 0, self.case_b.ids)],
        })
        self.assertNotIn(poa, self._visible(self.lawyer_a, "law.power.attorney"))
        self.assertIn(poa, self._visible(self.lawyer_b, "law.power.attorney"))

    def test_lawyer_cannot_edit_courts(self):
        with self.assertRaises(AccessError):
            self.court.with_user(self.lawyer_a).write({"name": "Hacked"})

    def test_dashboard_respects_rules(self):
        self.case_a.fee_total = 100
        self.case_b.fee_total = 1000
        data_a = self.env["law.case"].with_user(self.lawyer_a).get_dashboard_data()
        data_mgr = self.env["law.case"].with_user(self.manager).get_dashboard_data()
        self.assertEqual(data_a["kpi"]["open_cases"], 1)
        self.assertEqual(data_a["finance"]["fee_total"], 100)
        self.assertGreaterEqual(data_mgr["finance"]["fee_total"], 1100)
