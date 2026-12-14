import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("law_dashboard_tour", {
    steps: () => [
        {
            content: "The dashboard shows the KPI cards",
            trigger: ".o_law_dashboard .o_law_kpi:first-child",
            run: "click",
        },
        {
            content: "Clicking a KPI opens the matching list",
            trigger: ".o_list_view",
        },
    ],
});
