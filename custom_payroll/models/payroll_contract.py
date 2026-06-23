from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class CustomPayrollContract(models.Model):
    _name = "custom_payroll.contract"
    _description = "Payroll Contract"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_start desc"

    _check_wage_value = models.Constraint(
            "CHECK(wage >= 0)",
            "Monthly wage must be greater than or equal to zero.",
    )


    name = fields.Char(
        string="Contract Reference",
        required=True,
        copy=False,
        default=lambda self: _("New"),
        tracking=True,
    )

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="cascade",
        tracking=True,
    )

    date_start = fields.Date(
        string="Start Date",
        required=True,
        tracking=True,
    )

    date_end = fields.Date(
        string="End Date",
        tracking=True,
    )

    wage = fields.Float(
        string="Monthly Gross Wage",
        required=True,
        digits="Payroll",
        tracking=True,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("running", "Running"),
            ("expired", "Expired"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,

    )

    currency_id = fields.Many2one(
        related="company_id.currency_id",
        store=True,
        readonly=True,
    )

    active = fields.Boolean(
        default=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "custom_payroll.contract"
                ) or _("New")
        return super().create(vals_list)

    @api.constrains("date_start", "date_end")
    def _check_contract_dates(self):
        for contract in self:
            if (
                contract.date_end
                and contract.date_start
                and contract.date_end < contract.date_start
            ):
                raise ValidationError(
                    _("End Date cannot be earlier than Start Date.")
                )

    @api.constrains("employee_id", "state")
    def _check_running_contract(self):
        """
        Allow only one running contract per employee.
        """
        for contract in self:
            if contract.state != "running":
                continue

            duplicate = self.search(
                [
                    ("id", "!=", contract.id),
                    ("employee_id", "=", contract.employee_id.id),
                    ("state", "=", "running"),
                ],
                limit=1,
            )

            if duplicate:
                raise ValidationError(
                    _(
                        "The employee already has another running contract."
                    )
                )

    def action_set_running(self):
        self.write({"state": "running"})

    def action_set_draft(self):
        self.write({"state": "draft"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_expire(self):
        self.write({"state": "expired"})