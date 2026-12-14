from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import LawCommon


@tagged("post_install", "-at_install")
class TestHearing(LawCommon):

    def setUp(self):
        super().setUp()
        self.hearing = self.env["law.hearing"].create({
            "case_id": self.case_a.id, "hearing_date": self.in_days(1),
        })

    def _postpone(self, **vals):
        action = self.hearing.with_user(self.lawyer_a).action_postpone()
        wizard = self.env[action["res_model"]].with_user(self.lawyer_a).with_context(action["context"]).create({
            "new_date": self.in_days(15), "reason": "Defendant absent", **vals,
        })
        return wizard.action_confirm()

    def test_postpone_creates_next_hearing_and_notifies_client(self):
        result = self._postpone()
        new = self.env["law.hearing"].browse(result["res_id"])
        self.assertEqual(self.hearing.state, "postponed")
        self.assertEqual(self.hearing.postpone_reason, "Defendant absent")
        self.assertEqual(self.hearing.next_hearing_id, new)
        self.assertEqual(new.previous_hearing_id, self.hearing)
        self.assertEqual(new.state, "scheduled")
        self.assertEqual(self.case_a.next_hearing_date, new.hearing_date)
        message = new.message_ids.filtered(lambda m: m.message_type == "comment")
        self.assertEqual(len(message), 1)
        self.assertIn(self.client, message.partner_ids)
        self.assertIn(self.case_a.name, message.body)

    def test_postpone_without_notification(self):
        result = self._postpone(notify_client=False)
        new = self.env["law.hearing"].browse(result["res_id"])
        self.assertFalse(new.message_ids.filtered(lambda m: m.message_type == "comment"))

    def test_postpone_rejects_earlier_date(self):
        with self.assertRaises(UserError):
            self._postpone(new_date=self.in_days(0))

    def test_reminder_cron(self):
        self.env["law.hearing"]._cron_hearing_reminders()
        self.assertTrue(self.hearing.reminder_sent)
        self.assertEqual(self.case_a.activity_ids.user_id, self.lawyer_a)
        self.env["law.hearing"]._cron_hearing_reminders()
        self.assertEqual(len(self.case_a.activity_ids), 1, "reminder must be sent once")
