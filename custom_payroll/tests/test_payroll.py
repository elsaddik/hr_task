from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError
from odoo.fields import Date


class TestPayrollComputation(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestPayrollComputation, cls).setUpClass()

        # 1. Setup Multi-Company Environment
        cls.company_a = cls.env['res.company'].create({'name': 'Company A'})
        cls.company_b = cls.env['res.company'].create({'name': 'Company B'})

        # 2. Setup Master Data for Company A
        cls.employee_a = cls.env['hr.employee'].with_company(cls.company_a).create({
            'name': 'Employee A',
            'company_id': cls.company_a.id,
        })

        cls.structure_a = cls.env['payroll.structure'].with_company(cls.company_a).create({
            'name': 'Base Structure Company A',
        })

        # Rule 1: Basic Salary (Fixed)
        cls.rule_basic = cls.env['payroll.rule'].with_company(cls.company_a).create({
            'name': 'Basic Salary',
            'code': 'BASIC',
            'category': 'basic',
            'sequence': 10,
            'amount_type': 'fixed',
            'fixed_amount': 5000.0,
            'structure_id': cls.structure_a.id,
        })

        # Rule 2: Percentage of Category Rule (Allowance = 10% of total BASIC category)

        cls.rule_allowance_pct = cls.env['payroll.rule'].with_company(cls.company_a).create({
            'name': 'Housing Allowance (10% of Basic Category)',
            'code': 'HRA',
            'category': 'allowance',
            'sequence': 20,
            'amount_type': 'percentage',

            'percentage': 10.0,
            'structure_id': cls.structure_a.id,
        })

        # Rule 3: Net Rule (Python Code combining categories)
        cls.rule_net = cls.env['payroll.rule'].with_company(cls.company_a).create({
            'name': 'Net Pay',
            'code': 'NET',
            'category': 'net',
            'sequence': 100,
            'amount_type': 'python',
            'python_code': 'result = categories.basic + categories.allowance',
            'structure_id': cls.structure_a.id,
        })

        cls.contract_a = cls.env['custom_payroll.contract'].with_company(cls.company_a).create({
            'name': 'Contract Employee A',
            'employee_id': cls.employee_a.id,
            'date_start': Date.to_date('2026-01-01'),

            'state': 'running',
            'wage': 5000.0,
            'company_id': cls.company_a.id,
        })

    def test_01_percentage_of_category_calculation(self):
        """ Test that a rule can dynamically compute a percentage based on an aggregated category value """

        # Create a payslip within Company A's environment
        payslip = self.env['payroll.payslip'].with_company(self.company_a).create({
            'employee_id': self.employee_a.id,
            'contract_id': self.contract_a.id,
            'structure_id': self.structure_a.id,
            'date_from': Date.to_date('2026-06-01'),
            'date_to': Date.to_date('2026-06-30'),
        })


        payslip.compute_sheet()


        lines = {line.code: line.amount for line in payslip.line_ids}

        # Assertions
        self.assertIn('BASIC', lines, "Basic salary line was not generated.")
        self.assertEqual(lines['BASIC'], 5000.0, "Basic Salary calculation mismatch.")

        # Test the critical percentage-of-category logic
        self.assertIn('HRA', lines, "Percentage of category allowance line was not generated.")
        # 10% of 5000.0 = 500.0
        self.assertEqual(lines['HRA'], 500.0, "Percentage of category calculation failed.")

        # Verify net summation dependencies
        self.assertEqual(lines['NET'], 5500.0, "Net pay compilation based on categories failed.")

    def test_02_multi_company_security_and_isolation(self):

        with self.assertRaises(UserError,
                               msg="System allowed processing across multi-company data context boundaries without a contract configuration error"):
            self.env['payroll.payslip'].with_company(self.company_b).create({
                'employee_id': self.employee_a.id,  # Belongs to Company A
                'date_from': Date.to_date('2026-06-01'),
                'date_to': Date.to_date('2026-06-30'),
            }).compute_sheet()