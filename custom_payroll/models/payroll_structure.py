from odoo import fields, models


class PayrollStructure(models.Model):
    _name = "payroll.structure"
    _description = "Salary Structure"
    _order = "name"

    name = fields.Char(
        required=True,
    )

    active = fields.Boolean(
        default=True,
    )

    rule_ids = fields.One2many(
        "payroll.rule",
        "structure_id",
        string="Salary Rules",
    )

    company_id = fields.Many2one(
        "res.company",
        default=lambda self: self.env.company,
        
    )