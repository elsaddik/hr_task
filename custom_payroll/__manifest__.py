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
        'views/payoll_run.xml',
        'views/payslip_dashboard_action.xml',
        'reports/payslip_report.xml',
        'reports/payslip_action_report.xml',

    ],

    'assets': {
        'web.assets_backend': [
            'custom_payroll/static/src/xml/payslip_dashboard.xml',
            # 'custom_payroll/static/src/xml/payslip_dashboard_action.xml',
            'custom_payroll/static/src/js/payslip_dashboard.js',

        ],
    },

    # Technical configuration
    'installable': True,
    'application': False,
    'auto_install': False,
}
