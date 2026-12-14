import base64

from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestHttp(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.portal_user = new_test_user(cls.env, "law_portal", groups="base.group_portal")
        cls.other_client = cls.env["res.partner"].create({"name": "Other client"})
        cls.lawyer = new_test_user(cls.env, "law_http", groups="lawyer_case_management.group_law_lawyer")
        Case = cls.env["law.case"]
        cls.own_case = Case.create({
            "title": "Portal case", "client_id": cls.portal_user.partner_id.id, "lawyer_id": cls.lawyer.id,
            "document_ids": [
                (0, 0, {"name": "Shared", "share_with_client": True,
                        "attachment": base64.b64encode(b"shared-content"), "attachment_name": "shared.txt"}),
                (0, 0, {"name": "Internal memo", "attachment": base64.b64encode(b"secret"),
                        "attachment_name": "memo.txt"}),
            ],
        })
        cls.other_case = Case.create({"title": "Not yours", "client_id": cls.other_client.id})

    def test_public_pages(self):
        for url in ("/law-firm", "/law-firm/request"):
            res = self.url_open(url)
            self.assertEqual(res.status_code, 200, url)
        self.assertIn('href="/law-firm/request"', self.url_open("/law-firm").text)

    def test_homepage_untouched(self):
        self.assertFalse(self.env.ref("lawyer_case_management.law_homepage", raise_if_not_found=False))

    def test_request_submit(self):
        form = self.url_open("/law-firm/request").text
        anchor = '<input type="hidden" name="csrf_token" value="'
        token = form.partition(anchor)[2].partition('"')[0]
        res = self.url_open("/law-firm/request/submit", data={
            "name": "Web Visitor", "phone": "0100", "case_type": "not-a-type", "csrf_token": token,
        })
        self.assertEqual(res.status_code, 200)
        request = self.env["law.consultation.request"].search([("name", "=", "Web Visitor")])
        self.assertEqual(request.case_type, "civil")

    def test_portal_access(self):
        self.authenticate("law_portal", "law_portal")
        cases = self.url_open("/my/cases").text
        self.assertIn(self.own_case.name, cases)
        self.assertNotIn(self.other_case.name, cases)

        detail = self.url_open(f"/my/cases/{self.own_case.id}").text
        self.assertIn("Shared", detail)
        self.assertNotIn("Internal memo", detail)

        res = self.url_open(f"/my/cases/{self.other_case.id}", allow_redirects=False)
        self.assertIn(res.status_code, (301, 302, 303))

    def test_portal_document_download(self):
        self.authenticate("law_portal", "law_portal")
        shared = self.own_case.document_ids.filtered("share_with_client")
        internal = self.own_case.document_ids - shared
        res = self.url_open(f"/my/cases/{self.own_case.id}/documents/{shared.id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.content, b"shared-content")
        res = self.url_open(f"/my/cases/{self.own_case.id}/documents/{internal.id}")
        self.assertEqual(res.status_code, 404)
        res = self.url_open(f"/my/cases/{self.other_case.id}/documents/{shared.id}")
        self.assertEqual(res.status_code, 404)

    def test_app_api(self):
        self.authenticate("law_http", "law_http")
        res = self.url_open("/law/app")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("__CSRF__", res.text)
        summary = self.url_open("/law/api/summary").json()
        self.assertIn("deadlines_week", summary)
        cases = self.url_open("/law/api/cases").json()
        self.assertEqual([c["id"] for c in cases], [self.own_case.id])
        detail = self.url_open(f"/law/api/cases/{self.other_case.id}")
        self.assertEqual(detail.status_code, 403)

    def test_dashboard_tour_loads(self):
        self.start_tour("/odoo/action-lawyer_case_management.action_law_dashboard", "law_dashboard_tour", login="admin")
