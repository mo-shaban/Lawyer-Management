import { Component, onWillStart, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { deserializeDate, deserializeDateTime, formatDate, formatDateTime } from "@web/core/l10n/dates";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatMonetary } from "@web/views/fields/formatters";

export class LawDashboard extends Component {
    static template = "lawyer_case_management.LawDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ data: null });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.data = await this.orm.call("law.case", "get_dashboard_data", []);
    }

    get kpis() {
        const k = this.state.data.kpi;
        const now = luxon.DateTime.now();
        const inWeek = now.plus({ days: 7 });
        const serialize = (dt) => dt.toUTC().toFormat("yyyy-MM-dd HH:mm:ss");
        return [
            {
                key: "open_cases", icon: "fa-briefcase", label: _t("Active Cases"), value: k.open_cases,
                open: () => this.openList("law.case", _t("Active Cases"), [["state", "in", ["open", "pending"]]]),
            },
            {
                key: "hearings_week", icon: "fa-gavel", label: _t("Hearings in 7 Days"), value: k.hearings_week,
                open: () => this.openList("law.hearing", _t("Hearings in 7 Days"), [
                    ["state", "=", "scheduled"],
                    ["hearing_date", ">=", serialize(now)],
                    ["hearing_date", "<=", serialize(inWeek)],
                ]),
            },
            {
                key: "deadlines_week", icon: "fa-hourglass-half", label: _t("Deadlines in 7 Days"),
                value: k.deadlines_week, warn: k.deadlines_week > 0,
                open: () => this.openList("law.case.deadline", _t("Deadlines"), [
                    ["state", "=", "open"],
                    ["deadline_date", "<=", inWeek.toFormat("yyyy-MM-dd")],
                ]),
            },
            {
                key: "overdue_tasks", icon: "fa-exclamation-triangle", label: _t("Overdue Tasks"),
                value: k.overdue_tasks, warn: k.overdue_tasks > 0,
                open: () => this.openList("law.task", _t("Overdue Tasks"), [["is_overdue", "=", true]]),
            },
            {
                key: "expiring_poa", icon: "fa-id-card-o", label: _t("Powers of Attorney to Renew"),
                value: k.expiring_poa, warn: k.expiring_poa > 0,
                open: () => this.openList("law.power.attorney", _t("Powers of Attorney to Renew"), [
                    ["status", "in", ["expiring", "expired"]],
                    ["case_ids.state", "in", ["open", "pending"]],
                ]),
            },
        ];
    }

    get finance() {
        const f = this.state.data.finance;
        return [
            { label: _t("Total Fees"), value: f.fee_total },
            { label: _t("Paid"), value: f.fee_paid },
            { label: _t("Due"), value: f.fee_due, warn: f.fee_due > 0 },
            { label: _t("Expenses"), value: f.expense_total },
            { label: _t("Profit"), value: f.profit, good: f.profit > 0 },
        ];
    }

    get maxStateCount() {
        return Math.max(1, ...this.state.data.states.map((s) => s.count));
    }

    money(value) {
        return formatMonetary(value, { currencyId: this.state.data.currency_id });
    }

    fmtDateTime(value) {
        return formatDateTime(deserializeDateTime(value), { showSeconds: false });
    }

    fmtDate(value) {
        return formatDate(deserializeDate(value));
    }

    openList(resModel, name, domain) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: resModel,
            views: [[false, "list"], [false, "form"]],
            domain,
        });
    }

    openRecord(resModel, resId) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            res_model: resModel,
            res_id: resId,
            views: [[false, "form"]],
        });
    }

    openState(state) {
        return this.openList("law.case", state.label, [["state", "=", state.key]]);
    }

    openAction(xmlId) {
        return this.action.doAction(xmlId);
    }
}

registry.category("actions").add("law_dashboard", LawDashboard);
