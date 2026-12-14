import functools
import os
from datetime import timedelta

from odoo import fields, http
from odoo.exceptions import AccessError
from odoo.http import request

APP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "app")

SW_JS = """
self.addEventListener('install', (e) => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', (e) => {
  // Network-first: the app always shows live Odoo data.
  e.respondWith(fetch(e.request));
});
"""


def _guard(func):
    """Turn access errors into a 403 JSON response."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AccessError:
            return request.make_json_response({"error": "forbidden"}, status=403)
    return wrapper


def _iso(dt):
    return dt.isoformat() + "Z" if dt else None


def _case_row(c):
    return {
        "id": c.id,
        "name": c.name,
        "title": c.title or "",
        "client": c.client_id.name or "",
        "state": c.state,
    }


def _hearing_row(h):
    return {
        "id": h.id,
        "case_id": h.case_id.id,
        "case_name": h.case_id.name,
        "court": h.court_id.name or "",
        "hearing_date": _iso(h.hearing_date),
        "state": h.state,
    }


def _deadline_row(d):
    return {
        "id": d.id,
        "name": d.display_name,
        "case_id": d.case_id.id,
        "deadline_date": d.deadline_date.isoformat() if d.deadline_date else None,
        "days_left": d.days_left,
        "is_overdue": d.is_overdue,
    }


def _task_row(t):
    return {
        "id": t.id,
        "name": t.name,
        "case_id": t.case_id.id,
        "case_name": t.case_id.name,
        "deadline": t.deadline.isoformat() if t.deadline else None,
        "state": t.state,
        "is_overdue": t.is_overdue,
    }


class LawApi(http.Controller):

    # ---------- App shell ----------
    @http.route("/law/app", type="http", auth="user")
    def app_shell(self, **kw):
        with open(os.path.join(APP_DIR, "index.html"), encoding="utf-8") as f:
            html = f.read()
        lang = request.env.user.lang or "en_US"
        is_rtl = request.env["res.lang"]._get_data(code=lang).direction == "rtl"
        html = (html.replace("__CSRF__", request.csrf_token())
                    .replace("__LANG__", lang.replace("_", "-"))
                    .replace("__DIR__", "rtl" if is_rtl else "ltr"))
        return request.make_response(html, headers=[
            ("Content-Type", "text/html; charset=utf-8"),
            ("Cache-Control", "no-store"),
        ])

    @http.route("/law/sw.js", type="http", auth="public")
    def service_worker(self, **kw):
        return request.make_response(SW_JS, headers=[
            ("Content-Type", "application/javascript; charset=utf-8"),
            ("Service-Worker-Allowed", "/law/"),
        ])

    # ---------- Read endpoints ----------
    @http.route("/law/api/summary", type="http", auth="user")
    @_guard
    def summary(self, **kw):
        Case = request.env["law.case"]
        Hearing = request.env["law.hearing"]
        Task = request.env["law.task"]
        now = fields.Datetime.now()
        today = fields.Date.context_today(Task)
        return request.make_json_response({
            "open_cases": Case.search_count([("state", "in", ["open", "pending"])]),
            "hearings_week": Hearing.search_count([
                ("state", "=", "scheduled"),
                ("hearing_date", ">=", now),
                ("hearing_date", "<=", now + timedelta(days=7)),
            ]),
            "overdue_tasks": Task.search_count([("is_overdue", "=", True)]),
            "deadlines_week": request.env["law.case.deadline"].search_count([
                ("state", "=", "open"),
                ("deadline_date", "<=", today + timedelta(days=7)),
            ]),
            "open_tasks": Task.search_count([("state", "!=", "done")]),
        })

    @http.route("/law/api/cases", type="http", auth="user")
    @_guard
    def cases(self, state="", q="", **kw):
        domain = []
        if state:
            domain.append(("state", "=", state))
        if q:
            domain += ["|", ("name", "ilike", q), ("client_id.name", "ilike", q)]
        records = request.env["law.case"].search(domain, order="id desc", limit=100)
        return request.make_json_response([_case_row(c) for c in records])

    @http.route("/law/api/cases/<int:case_id>", type="http", auth="user")
    @_guard
    def case_detail(self, case_id, **kw):
        c = request.env["law.case"].browse(case_id).exists()
        if not c:
            return request.make_json_response({"error": "not_found"}, status=404)
        row = _case_row(c)
        row.update({
            "opposing_party": c.opposing_party or "",
            "court": c.court_id.name or "",
            "currency": c.currency_id.symbol or c.currency_id.name or "",
            "fee_total": c.fee_total,
            "fee_paid": c.fee_paid,
            "fee_due": c.fee_due,
            "expense_total": c.expense_total,
            "hearings": [_hearing_row(h) for h in c.hearing_ids],
            "tasks": [_task_row(t) for t in c.task_ids.filtered(lambda t: t.state != "done")],
            "deadlines": [_deadline_row(d) for d in c.deadline_ids.filtered(lambda d: d.state == "open")],
        })
        return request.make_json_response(row)

    @http.route("/law/api/hearings/upcoming", type="http", auth="user")
    @_guard
    def upcoming_hearings(self, **kw):
        since = fields.Datetime.now() - timedelta(days=1)
        records = request.env["law.hearing"].search(
            [("hearing_date", ">=", since), ("state", "=", "scheduled")],
            order="hearing_date", limit=50)
        return request.make_json_response([_hearing_row(h) for h in records])

    @http.route("/law/api/tasks", type="http", auth="user")
    @_guard
    def open_tasks(self, **kw):
        records = request.env["law.task"].search([("state", "!=", "done")], order="deadline, id", limit=200)
        return request.make_json_response([_task_row(t) for t in records])

    # ---------- Write endpoint ----------
    @http.route("/law/api/tasks/<int:task_id>/done", type="http", auth="user",
                methods=["POST"], csrf=True)
    @_guard
    def task_done(self, task_id, **kw):
        task = request.env["law.task"].browse(task_id).exists()
        if not task:
            return request.make_json_response({"error": "not_found"}, status=404)
        task.action_done()
        return request.make_json_response({"ok": True})
