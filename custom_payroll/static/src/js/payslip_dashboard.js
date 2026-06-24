/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PayrollDashboard extends Component {
    static template = "custom_payroll.DashboardMainTemplate";
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        // Setup reactive state
        this.state = useState({
            kpis: {
                draft: 0,
                computed: 0,
                done: 0,
                totalGross: 0.0,
                totalDeduction: 0.0,
                totalNet: 0.0
            },
            recentDrafts: []
        });


        onWillStart(async () => {
            try {
                const data = await this.orm.call("payroll.payslip", "get_dashboard_data", []);
                Object.assign(this.state, data);
            } catch (error) {
                console.error("Dashboard data fetch failed:", error);
            }
        });
    }

    // Opens the form view of a specific payslip
    openPayslip(payslipId) {
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'payroll.payslip',
            res_id: payslipId,
            views: [[false, 'form']],
            target: 'current'
        });
    }
}

// Bind template
// PayrollDashboard.template = "custom_payroll.DashboardMainTemplate";

// Register as a Client Action (Full Page View)
registry.category("actions").add("custom_payroll.payroll_dashboard_client_action", PayrollDashboard);