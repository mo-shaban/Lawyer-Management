from odoo import _, http
from odoo.http import request


class LawFirmWebsite(http.Controller):

    @http.route("/law-firm/request", type="http", auth="public", website=True)
    def request_form(self, **kw):
        return request.render("lawyer_case_management.law_request_form", {})

    @http.route(
        "/law-firm/request/submit",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        csrf=True,
    )
    def request_submit(self, **post):
        name = (post.get("name") or "").strip()
        phone = (post.get("phone") or "").strip()
        if not name or not phone:
            return request.render(
                "lawyer_case_management.law_request_form",
                {"error": _("Name and phone are required.")},
            )
        request.env["law.consultation.request"].sudo().create({
            "name": name,
            "phone": phone,
            "email": (post.get("email") or "").strip() or False,
            "case_type": post.get("case_type") or "civil",
            "message": (post.get("message") or "").strip() or False,
        })
        return request.render("lawyer_case_management.law_request_thanks", {})
