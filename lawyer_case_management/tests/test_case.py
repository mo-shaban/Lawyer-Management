from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import LawCommon


@tagged("post_install", "-at_install")
class TestCase(LawCommon):

    def test_sequence_and_display_name(self):
        self.assertNotEqual(self.case_a.name, "New")
        self.assertEqual(self.case_a.display_name, f"{self.case_a.name} - Case of A")

    def test_name_search_by_title_and_client(self):
        Case = self.env["law.case"]
        self.assertIn(self.case_a.id, [r[0] for r in Case.name_search("Case of A")])
        self.assertIn(self.case_a.id, [r[0] for r in Case.name_search("Client X")])
        self.assertIn(self.case_a.id, [r[0] for r in Case.name_search(self.case_a.name)])

    def test_fees_and_profit(self):
        self.case_a.write({
            "fee_total": 1000, "fee_paid_manual": 400,
            "expense_ids": [(0, 0, {"name": "Stamp", "amount": 50})],
        })
        self.assertEqual(self.case_a.fee_due, 600)
        self.assertEqual(self.case_a.expense_total, 50)
        self.assertEqual(self.case_a.profit, 350)
        with self.assertRaises(ValidationError):
            self.case_a.fee_paid_manual = 2000

    def test_next_hearing_date(self):
        later, sooner = self.in_days(10), self.in_days(3)
        self.case_a.write({"hearing_ids": [
            (0, 0, {"hearing_date": later}),
            (0, 0, {"hearing_date": sooner}),
            (0, 0, {"hearing_date": self.in_days(1), "state": "cancelled"}),
        ]})
        self.assertEqual(self.case_a.next_hearing_date, sooner)

    def test_task_overdue_search(self):
        yesterday = fields.Date.today() - timedelta(days=1)
        late = self.env["law.task"].create({"name": "Late", "case_id": self.case_a.id, "deadline": yesterday})
        done = self.env["law.task"].create({
            "name": "Done", "case_id": self.case_a.id, "deadline": yesterday, "state": "done",
        })
        overdue = self.env["law.task"].search([("is_overdue", "=", True)])
        self.assertIn(late, overdue)
        self.assertNotIn(done, overdue)
        self.assertIn(done, self.env["law.task"].search([("is_overdue", "=", False)]))

    def test_overdue_task_cron(self):
        task = self.env["law.task"].create({
            "name": "Late", "case_id": self.case_a.id, "user_id": self.lawyer_a.id,
            "deadline": fields.Date.today() - timedelta(days=1),
        })
        self.env["law.task"]._cron_overdue_task_reminders()
        self.assertTrue(task.reminded)
        self.assertEqual(self.case_a.activity_ids.user_id, self.lawyer_a)

    def test_consultation_reuses_partner(self):
        request = self.env["law.consultation.request"].create({
            "name": "Someone", "phone": "123", "email": "CLIENT.X@example.com", "message": "<b>help</b>",
        })
        request.action_create_case()
        self.assertEqual(request.state, "converted")
        self.assertEqual(request.case_id.client_id, self.client)
        self.assertNotIn("<b>", request.case_id.description)

    def test_missing_power_attorney(self):
        self.assertTrue(self.case_a.missing_power_attorney)
        self.env["law.power.attorney"].create({
            "name": "P1", "client_id": self.client.id, "case_ids": [(6, 0, self.case_a.ids)],
        })
        self.assertFalse(self.case_a.missing_power_attorney)
