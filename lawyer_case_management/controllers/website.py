from odoo import _, http
from odoo.http import request


class LawFirmWebsite(http.Controller):

    def _case_types(self):
        return request.env["law.consultation.request"]._fields["case_type"]._description_selection(request.env)

    def _render_form(self, **values):
        return request.render("lawyer_case_management.law_request_form", {
            "case_types": self._case_types(),
            **values,
        })

    @http.route("/law-firm", type="http", auth="public", website=True, sitemap=True)
    def landing(self, **kw):
        return request.render("lawyer_case_management.law_firm_landing", {})

    @http.route("/law-firm/request", type="http", auth="public", website=True, sitemap=True)
    def request_form(self, **kw):
        return self._render_form()

    @http.route(
        "/law-firm/request/submit",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        csrf=True,
        sitemap=False,
    )
    def request_submit(self, **post):
        values = {key: (post.get(key) or "").strip() for key in ("name", "phone", "email", "case_type", "message")}
        if not values["name"] or not values["phone"]:
            return self._render_form(error=_("Name and phone are required."), values=values)
        case_types = dict(self._case_types())
        request.env["law.consultation.request"].sudo().create({
            "name": values["name"][:128],
            "phone": values["phone"][:32],
            "email": values["email"][:128] or False,
            "case_type": values["case_type"] if values["case_type"] in case_types else "civil",
            "message": values["message"][:4000] or False,
        })
        return request.render("lawyer_case_management.law_request_thanks", {})
