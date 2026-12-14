from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class LawCustomerPortal(CustomerPortal):
    """Clients see the cases where they (or their company) are the client.

    Records are read with sudo() because portal users have no access rights
    on law models; every route filters on the client's commercial partner first.
    """

    def _cases_domain(self):
        partner = request.env.user.partner_id.commercial_partner_id
        return [("client_id.commercial_partner_id", "=", partner.id)]

    def _get_client_case(self, case_id):
        case = request.env["law.case"].sudo().search(
            [("id", "=", case_id), *self._cases_domain()], limit=1
        )
        return case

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
        case = self._get_client_case(case_id)
        if not case:
            return request.redirect("/my")
        values = self._prepare_portal_layout_values()
        values.update({
            "case": case,
            "documents": case.document_ids.filtered("share_with_client"),
            "page_name": "law_case",
        })
        return request.render("lawyer_case_management.portal_my_case_detail", values)

    @http.route("/my/cases/<int:case_id>/documents/<int:document_id>", type="http", auth="user")
    def portal_case_document(self, case_id, document_id, **kw):
        case = self._get_client_case(case_id)
        document = case.document_ids.filtered(lambda d: d.id == document_id and d.share_with_client)
        if not document or not document.attachment:
            raise request.not_found()
        stream = request.env["ir.binary"]._get_stream_from(
            document, "attachment", filename=document.attachment_name or document.name,
        )
        return stream.get_response(as_attachment=True)
