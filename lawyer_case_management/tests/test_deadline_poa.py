from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import LawCommon


@tagged("post_install", "-at_install")
class TestDeadlineAndPowerOfAttorney(LawCommon):

    def test_deadline_date_from_type(self):
        appeal = self.env.ref("lawyer_case_management.deadline_type_appeal")
        start = fields.Date.today()
        deadline = self.env["law.case.deadline"].create({
            "case_id": self.case_a.id, "type_id": appeal.id, "start_date": start,
        })
        self.assertEqual(deadline.deadline_date, start + timedelta(days=appeal.default_days))
        self.assertEqual(deadline.user_id, self.lawyer_a)
        self.assertEqual(deadline.display_name, appeal.name)

    def test_deadline_overdue_and_cron(self):
        other = self.env.ref("lawyer_case_management.deadline_type_other")
        past = self.env["law.case.deadline"].create({
            "case_id": self.case_a.id, "type_id": other.id,
            "start_date": fields.Date.today() - timedelta(days=2),
        })
        far = self.env["law.case.deadline"].create({
            "case_id": self.case_a.id, "type_id": self.env.ref("lawyer_case_management.deadline_type_cassation").id,
        })
        self.assertTrue(past.is_overdue)
        self.assertIn(past, self.env["law.case.deadline"].search([("is_overdue", "=", True)]))
        self.env["law.case.deadline"]._cron_deadline_reminders()
        self.assertTrue(past.reminder_sent)
        self.assertFalse(far.reminder_sent)

    def test_power_attorney_status(self):
        today = fields.Date.today()
        Poa = self.env["law.power.attorney"]
        valid = Poa.create({"name": "V", "client_id": self.client.id})
        expiring = Poa.create({"name": "S", "client_id": self.client.id, "expiry_date": today + timedelta(days=10)})
        expired = Poa.create({
            "name": "E", "client_id": self.client.id,
            "issue_date": today - timedelta(days=400), "expiry_date": today - timedelta(days=1),
        })
        revoked = Poa.create({"name": "R", "client_id": self.client.id, "revoked": True})
        self.assertEqual(
            (valid | expiring | expired | revoked).mapped("status"),
            ["valid", "expiring", "expired", "revoked"],
        )
        all_poa = valid | expiring | expired | revoked
        self.assertEqual(Poa.search([("id", "in", all_poa.ids), ("status", "in", ["expiring", "expired"])]),
                         expiring | expired)
        self.assertEqual(Poa.search([("id", "in", all_poa.ids), ("status", "!=", "valid")]),
                         expiring | expired | revoked)

    def test_power_attorney_dates(self):
        with self.assertRaises(ValidationError):
            self.env["law.power.attorney"].create({
                "name": "X", "client_id": self.client.id,
                "issue_date": fields.Date.today(), "expiry_date": fields.Date.today() - timedelta(days=1),
            })

    def test_power_attorney_expiry_cron(self):
        poa = self.env["law.power.attorney"].create({
            "name": "S", "client_id": self.client.id, "lawyer_ids": [(6, 0, self.lawyer_a.ids)],
            "expiry_date": fields.Date.today() + timedelta(days=5), "case_ids": [(6, 0, self.case_a.ids)],
        })
        self.env["law.power.attorney"]._cron_expiry_reminders()
        self.assertTrue(poa.expiry_reminder_sent)
        self.assertEqual(poa.activity_ids.user_id, self.lawyer_a)
