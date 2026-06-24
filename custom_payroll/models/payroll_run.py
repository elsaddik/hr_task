from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PayrollRun(models.Model):
    _name = "payroll.run"
    _description = "Payroll Batch Run"
    _order = "id desc"
    _rec_name = "name"

    name = fields.Char(required=True)

    date_start = fields.Date(required=True)
    date_end = fields.Date(required=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('computed', 'Computed'),
        ('done', 'Confirmed'),
    ], default='draft')
    structure_id = fields.Many2one('payroll.structure')
    employee_ids = fields.Many2many(
        'hr.employee',
        string="Employees"
    )

    payslip_ids = fields.One2many(
        'payroll.payslip',
        'run_id',
        string="Payslips"
    )

    payslip_count = fields.Integer(
        compute="_compute_payslip_count"
    )

    # --------------------------------------------------------
    # COMPUTE
    # --------------------------------------------------------

    @api.depends('payslip_ids')
    def _compute_payslip_count(self):
        for rec in self:
            rec.payslip_count = len(rec.payslip_ids)

    def payroll_run_reset_to_draft(self):
        for slip in self.payslip_ids:
            slip.payslip_reset_to_draft()
        self.state = 'draft'

    def payroll_run_done(self):
        for slip in self.payslip_ids:
            slip.payslip_done()
        self.state = 'done'

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            if rec.date_start > rec.date_end:
                raise ValidationError(
                    _("Start date must be before end date.")
                )

    # --------------------------------------------------------
    # MAIN ACTION
    # --------------------------------------------------------

    def action_generate_payslips(self):
        for run in self:

            if not run.employee_ids:
                raise ValidationError(_("Please select employees."))

            Payslip = self.env['payroll.payslip']
            payslips = []

            for emp in run.employee_ids:

                contract = self.env['custom_payroll.contract'].search([
                    ('employee_id', '=', emp.id),
                    ('state', '=', 'running')
                ], limit=1)

                if not contract:
                    continue

                slip = self.env['payroll.payslip'].search([
                    ('employee_id', '=', emp.id),
                    ('run_id', '=', run.id),
                ], limit=1)

                if slip:
                    # RECOMPUTE SAFE (Enterprise way)
                    slip.line_ids.unlink()
                else:
                    slip = Payslip.create({
                        'employee_id': emp.id,
                        'contract_id': contract.id,
                        'structure_id': run.structure_id.id if run.structure_id else False,
                        'date_from': run.date_start,
                        'date_to': run.date_end,
                        'run_id': run.id,
                    })

                payslips.append(slip)

            # auto compute all
            for slip in payslips:
                slip.compute_sheet()

            run.state = 'computed'

            return {
                'type': 'ir.actions.act_window',
                'name': _('Payslips'),
                'res_model': 'payroll.payslip',
                'view_mode': 'list,form',
                'domain': [('id', 'in', [p.id for p in payslips])],
            }

    # --------------------------------------------------------
    # SMART BUTTON
    # --------------------------------------------------------

    def action_view_payslips(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Payslips',
            'res_model': 'payroll.payslip',
            'view_mode': 'list,form',
            'domain': [('run_id', '=', self.id)],
        }