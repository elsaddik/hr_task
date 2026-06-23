from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PayrollRule(models.Model):
    _name = "payroll.rule"
    _description = "Salary Rule"
    _order = "sequence, id"
    _rec_name = "name"


    _code_unique = models.Constraint(
        "unique(code)",
        _("Rule code must be unique."),
    )


    # -------------------------------------------------------------------------
    # General
    # -------------------------------------------------------------------------

    name = fields.Char(
        string="Rule Name",
        required=True,
        translate=True,
    )

    code = fields.Char(
        string="Code",
        required=True,
        help="Unique technical code used by other salary rules.",
    )

    sequence = fields.Integer(
        string="Sequence",
        default=10,
        help="Rules are computed in ascending order.",
    )

    structure_id = fields.Many2one(
        "payroll.structure",
        string="Salary Structure",
        required=True,
        ondelete="cascade",
    )

    active = fields.Boolean(
        default=True,
    )

    # -------------------------------------------------------------------------
    # Category
    # -------------------------------------------------------------------------

    category = fields.Selection(
        [
            ("basic", "Basic"),
            ("allowance", "Allowance"),
            ("deduction", "Deduction"),
            ("gross", "Gross"),
            ("net", "Net"),
        ],
        string="Category",
        required=True,
        default="basic",
    )

    # -------------------------------------------------------------------------
    # Condition
    # -------------------------------------------------------------------------

    condition_select = fields.Selection(
        [
            ("always", "Always True"),
            ("range", "Range"),
            ("python", "Python Condition"),
        ],
        string="Apply If",
        default="always",
        required=True,
    )

    condition_range_min = fields.Float(
        string="Minimum Wage",
    )

    condition_range_max = fields.Float(
        string="Maximum Wage",
    )

    condition_python = fields.Text(
        string="Python Condition",
        default="""
# Available variables
# -------------------
# employee
# contract
# payslip
# categories
# rules
#
# Return True or False

result = contract.wage > 5000
""",
        help="""
Available variables

employee
    Current employee.

contract
    Employee contract.

payslip
    Current payslip.

categories
    Previously computed category totals.

rules
    Previously computed salary rules.

Examples

result = contract.wage > 5000

result = employee.department_id.name == "IT"

result = categories.BASIC > 1000

result = rules.BASIC > 0
""",
    )

    # -------------------------------------------------------------------------
    # Computation
    # -------------------------------------------------------------------------

    amount_type = fields.Selection(
        [
            ("fixed", "Fixed Amount"),
            ("percentage", "Percentage of Wage"),
            ("python", "Python Code"),
        ],
        string="Amount Type",
        default="fixed",
        required=True,
    )

    fixed_amount = fields.Float(
        string="Fixed Amount",
    )

    percentage = fields.Float(
        string="Percentage",
        help="Example: 10 means 10% of the employee monthly wage.",
    )

    python_code = fields.Text(
        string="Python Code",
        default="""
# Available variables
# -------------------
# employee
# contract
# payslip
# categories
# rules
#
# Assign the final amount to 'result'

result = contract.wage
""",
        help="""
Available variables

employee
    Current employee.

contract
    Current contract.

payslip
    Current payslip.

categories
    Dictionary containing already computed category totals.

rules
    Dictionary containing already computed salary rules.

Examples

result = contract.wage * 0.10

result = categories.BASIC * 0.20

result = rules.BASIC + rules.ALLOWANCE

result = categories.GROSS - categories.DEDUCTION
""",
    )

    # -------------------------------------------------------------------------
    # Constraints
    # -------------------------------------------------------------------------

    @api.constrains("percentage")
    def _check_percentage(self):
        for rule in self:
            if rule.percentage < 0:
                raise ValidationError(_("Percentage cannot be negative."))

    @api.constrains("condition_range_min", "condition_range_max")
    def _check_range(self):
        for rule in self:
            if (
                rule.condition_select == "range"
                and rule.condition_range_max
                and rule.condition_range_min > rule.condition_range_max
            ):
                raise ValidationError(
                    _("Minimum Wage cannot be greater than Maximum Wage.")
                )

    @api.constrains("python_code", "condition_python")
    def _check_python_required(self):
        for rule in self:
            if (
                rule.amount_type == "python"
                and not rule.python_code.strip()
            ):
                raise ValidationError(
                    _("Python Code cannot be empty.")
                )

            if (
                rule.condition_select == "python"
                and not rule.condition_python.strip()
            ):
                raise ValidationError(
                    _("Python Condition cannot be empty.")
                )