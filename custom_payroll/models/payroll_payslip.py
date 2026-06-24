from odoo import models, fields, api, _
from odoo.exceptions import UserError,ValidationError
from odoo.tools.safe_eval import safe_eval
import calendar
import logging
from datetime import date

_logger = logging.getLogger(__name__)

class BrowsableObject:
    def __init__(self, data):
        self.data = data


    def __getattr__(self, attr):
        return self.data.get(attr.lower(), self.data.get(attr, 0.0))



class PayrollPayslip(models.Model):
    _name = 'payroll.payslip'
    _description = 'Payroll Payslip'
    _inherit = ['mail.thread', 'mail.activity.mixin']



    @api.model
    def _default_date_to(self):
        today = fields.Date.context_today(self)
        last_day = calendar.monthrange(today.year, today.month)[1]
        return today.replace(day=last_day)

    @api.model
    def _default_date_from(self):
        today = fields.Date.context_today(self)
        return today.replace(day=1)

    employee_id = fields.Many2one('hr.employee', string='Employee', required=True,
                                )
    contract_id = fields.Many2one('custom_payroll.contract', string='Contract',
                                  readonly=True)
    structure_id = fields.Many2one('payroll.structure', string='Salary Structure',
                                    )
    date_from = fields.Date(string='From', required=True, default=_default_date_from,
                           )
    date_to = fields.Date(string='To', required=True, default=_default_date_to,
                          )
    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
        readonly=True,
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('computed', 'Computed'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', index=True, readonly=True, tracking=True)

    line_ids = fields.One2many('payroll.payslip.line', 'payslip_id', string='Payslip Lines', readonly=True)
    run_id = fields.Many2one('payroll.run', ondelete='cascade')

    @api.depends("employee_id", "date_from", "date_to")
    def _compute_display_name(self):
        for rec in self:
            if rec.employee_id and rec.date_from and rec.date_to:
                rec.display_name = (
                    f"{rec.employee_id.name} "
                    f"({rec.date_from} - {rec.date_to})"
                )
            elif rec.employee_id:
                rec.display_name = rec.employee_id.name
            else:
                rec.display_name = "New Payslip"

    @api.onchange('employee_id', 'date_from', 'date_to')
    def _onchange_employee(self):
        """Automatically match contract  when employee changes"""
        if self.employee_id:
            # Look for active contracts within the date range
            contract = self.env['custom_payroll.contract'].search([
                ('employee_id', '=', self.employee_id.id),
                ('state', '=', 'running')
            ], limit=1)

            if contract:
                self.contract_id = contract.id
            else:
                self.contract_id = False

    @api.constrains('employee_id', 'contract_id')
    def _check_contract(self):
        for rec in self:
            if rec.employee_id and not rec.contract_id:
                raise ValidationError(
                    "No active contract found for this employee."
                )
    def payslip_done(self):
        if self.state=='computed':
            self.write({'state': 'done'})

    def payslip_canceled(self):
        if self.state=='draft':
            self.write({'state': 'cancelled'})

    def payslip_reset_to_draft(self):
            self.write({'state': 'draft'})

    def compute_sheet(self):
        for payslip in self:

            # --------------------------------------------------
            # Validate Payslip
            # --------------------------------------------------
            if not payslip.contract_id:
                raise UserError(
                    _("Configuration Error: No contract is assigned to %s.")
                    % payslip.employee_id.name
                )

            if not payslip.structure_id:
                raise UserError(
                    _("Configuration Error: No salary structure is defined for %s.")
                    % payslip.employee_id.name
                )

            # Remove previous computation
            payslip.line_ids.unlink()

            # --------------------------------------------------
            # Runtime dictionaries
            # --------------------------------------------------
            categories_dict = {}
            rules_dict = {}

            categories = BrowsableObject(categories_dict)
            rules = BrowsableObject(rules_dict)

            eval_context = {
                "payslip": payslip,
                "employee": payslip.employee_id,
                "contract": payslip.contract_id,
                "categories": categories,
                "rules": rules,
            }

            lines = []

            # --------------------------------------------------
            # Compute Rules
            # --------------------------------------------------
            sorted_rules = payslip.structure_id.rule_ids.sorted(
                key=lambda r: r.sequence
            )

            for rule in sorted_rules:

                # ==============================================
                # Evaluate Condition
                # ==============================================
                condition = True

                if rule.condition_select == "python":
                    try:
                        localdict = dict(eval_context)

                        safe_eval(
                            rule.condition_python,
                            localdict,
                            mode="exec"
                        )

                        condition = bool(localdict.get("result", False))

                    except Exception as e:
                        _logger.exception(
                            "Condition error in rule %s",
                            rule.code
                        )
                        condition = False

                if not condition:
                    continue

                # ==============================================
                # Compute Amount
                # ==============================================
                amount = 0.0

                try:

                    if rule.amount_type == "fixed":

                        amount = rule.fixed_amount

                    elif rule.amount_type == "percentage":

                        amount = payslip.contract_id.wage * (rule.percentage / 100.0)

                    elif rule.amount_type == "python":

                        localdict = dict(eval_context)

                        safe_eval(
                            rule.python_code,
                            localdict,
                            mode="exec"
                        )

                        amount = float(localdict.get("result", 0.0))

                except ZeroDivisionError:

                    _logger.warning(
                        "Division by zero in rule %s",
                        rule.code
                    )

                    amount = 0.0

                except Exception:

                    _logger.exception(
                        "Amount computation failed for rule %s",
                        rule.code
                    )

                    amount = 0.0

                # ==============================================
                # Update Categories
                # ==============================================
                category = (rule.category or "basic").lower()

                categories_dict[category] = (
                        categories_dict.get(category, 0.0)
                        + amount
                )

                # ==============================================
                # Update Rules
                # ==============================================
                rules_dict[rule.code] = amount

                # ==============================================
                # Create Payslip Line
                # ==============================================
                lines.append({
                    "payslip_id": payslip.id,
                    "sequence": rule.sequence,
                    "code": rule.code,
                    "name": rule.name,
                    "category": category,
                    "amount": amount,
                })

            if lines:
                self.env["payroll.payslip.line"].create(lines)

            payslip.state = "computed"

        return True

    @api.model
    def get_dashboard_data(self):

        today = date.today()

        start_of_month = today.replace(day=1)

        # 1. KPI Counts
        all_payslips = self.search([])
        draft_count = len(all_payslips.filtered(lambda p: p.state == 'draft'))
        computed_count = len(all_payslips.filtered(lambda p: p.state == 'computed'))
        done_count = len(all_payslips.filtered(lambda p: p.state == 'done'))

        # 2. Financial Totals (Current Month only)
        current_month_payslips = self.search([
            ('date_from', '>=', start_of_month),
            ('state', 'in', ['computed', 'done'])
        ])

        total_gross = sum(
            current_month_payslips.mapped('line_ids').filtered(lambda l: l.category == 'gross').mapped('amount'))
        total_deduction = sum(
            current_month_payslips.mapped('line_ids').filtered(lambda l: l.category == 'deduction').mapped('amount'))
        total_net = sum(
            current_month_payslips.mapped('line_ids').filtered(lambda l: l.category == 'net').mapped('amount'))

        # 3. Recent Drafts needing attention
        recent_drafts = self.search_read(
            [('state', '=', 'draft')],
            ['id', 'employee_id', 'date_from', 'date_to'],
            limit=5,
            order='date_from asc'
        )

        # Format employee names safely for the frontend
        for draft in recent_drafts:
            draft['employee_name'] = draft['employee_id'][1] if draft['employee_id'] else 'Unknown'

        return {
            'kpis': {
                'draft': draft_count,
                'computed': computed_count,
                'done': done_count,
                'totalGross': round(total_gross, 2),
                'totalDeduction': round(total_deduction, 2),
                'totalNet': round(total_net, 2)
            },
            'recentDrafts': recent_drafts
        }




class PayrollPayslipLine(models.Model):
    _name = 'payroll.payslip.line'
    _description = 'Payslip Line'
    _order = 'sequence'

    payslip_id = fields.Many2one('payroll.payslip', string='Payslip', ondelete='cascade', required=True)
    code = fields.Char(string='Code', required=True)
    name = fields.Char(string='Name', required=True)
    category = fields.Char(string='Category',
                           required=True)
    amount = fields.Float(string='Amount', digits=(16, 2), default=0.0)
    sequence = fields.Integer(string='Sequence', default=5,
                              help="Determines display layout ordering matching the rules execution.")