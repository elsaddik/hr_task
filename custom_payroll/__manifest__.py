{
    'name': 'Custom Payroll',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Manage custom employee payroll contracts, structures, and salary rules.',
    'description': """
Custom Payroll Management
=========================
This module provides a tailored payroll management system.
    """,
    'author': 'Abd Elsadek',
    'license': 'LGPL-3',

    # Dependencies required for this module to work
    'depends': [
        'base',
        'hr',
    ],

    # Always loaded files (Security first, Data second, Views/Menus third)
    'data': [
        'security/payroll_groups_rules.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'views/payroll_contract.xml',
        'views/payroll_structure.xml',
        'views/payroll_rule.xml',
        'views/payroll_payslip.xml',
    ],

    # Technical configuration
    'installable': True,
    'application': False,
    'auto_install': False,
}