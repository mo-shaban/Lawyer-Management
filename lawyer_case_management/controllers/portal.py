from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class LawCustomerPortal(CustomerPortal):

    def _cases_domain(self):
        partner = request.env.user.partner_id.commercial_partner_id
        return [("client_id.commercial_partner_id", "=", partner.id)]

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "case_count" in counters:
            values["case_count"] = request.env["law.case"].sudo().search_count(self._cases_domain())
        return values

    @http.route("/my/cases", type="http", auth="user", website=True)
    def portal_my_cases(self, **kw):
        cases = request.env["law.case"].sudo().search(self._cases_domain(), order="id desc")
        values = self._prepare_portal_layout_values()
        values.update({"cases": cases, "page_name": "law_cases"})
        return request.render("lawyer_case_management.portal_my_cases", values)

    @http.route("/my/cases/<int:case_id>", type="http", auth="user", website=True)
    def portal_my_case(self, case_id, **kw):
        case = request.env["law.case"].sudo().browse(case_id)
        partner = request.env.user.partner_id.commercial_partner_id
        if not case.exists() or case.client_id.commercial_partner_id != partner:
            return request.redirect("/my")
        values = self._prepare_portal_layout_values()
        values.update({"case": case, "page_name": "law_cases"})
        return request.render("lawyer_case_management.portal_my_case_detail", values)
