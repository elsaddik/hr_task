# Custom Payroll Module

## Overview

The **Custom Payroll** module provides a simplified payroll management system for Odoo. It allows administrators to manage payroll structures, salary rules, employee contracts, and payroll computation through configurable salary rules. The module also includes a payroll dashboard for monitoring payroll statistics and recent payslips.

---

# Features

* Payroll Structures
* Salary Rules

  * Fixed Amount
  * Percentage-Based
  * Python Expression
* Employee Contracts
* Payslip Generation
* Payslip batch 
* Salary Rule Categories
* Payroll Dashboard (OWL)
* Multi-company support
* Automated unit tests

---

# Requirements

* Odoo 19 Community
* Python 3.11+ (or the version supported by your Odoo installation)
* PostgreSQL

No third-party Python libraries are required beyond Odoo's standard dependencies.

---

# Installation

1. Copy the module into your custom addons directory.

2. Update the addons path if necessary.

3. Restart the Odoo server.

4. Update the Apps List.

5. Install the module from the Apps menu or using the command line:

```bash
odoo-bin -d <database_name> -i custom_payroll
```

To upgrade the module after changes:

```bash
odoo-bin -d <database_name> -u custom_payroll
```

---

# Dependencies

The module depends on the following Odoo modules:

* base
* mail
* hr

(Include additional dependencies if they are added in the module manifest.)

---

# Demo Data

The module does not require demo data to function.

For testing the payroll workflow, create the following records:

1. Company
2. Employee
3. Payroll Structure
4. Salary Rules
5. Employee Contract
6. Payslip

Alternatively, the included automated test suite creates all required records programmatically.

---

# Running Tests

Execute the automated tests using:

```bash
odoo-bin \
-d <database_name> \
-u custom_payroll \
--test-enable \
--stop-after-init
```

The test suite covers:

* Payroll computation
* Fixed salary rules
* Percentage-of-category salary rules
* Python salary rules
* Multi-company isolation

---

# Payroll Workflow

1. Create a Payroll Structure.
2. Add Salary Rules to the structure.
3. Create an Employee.
4. Create an Employee Contract .
5. Generate a Payslip.
6. Compute the payslip.
7. Review generated payslip lines.

---

# Dashboard

The module includes an OWL-based Payroll Dashboard displaying:

* Total Gross Payroll
* Total Deductions
* Net Payroll
* Draft Payslips
* Computed Payslips
* Completed Payslips


---

# Assumptions

* Every employee has one active contract during payroll computation.
* Salary rules are evaluated according to their sequence.
* Percentage rules can reference previously computed salary categories.
* Python salary rules execute within Odoo's safe evaluation environment.
* Payslip computation assumes the required payroll structure and salary rules are correctly configured.

---




# Project Structure

```
```text
custom_payroll/
├── models/
├── reports/
├── views/
├── security/
├── static/
│   ├── src/
│   │   ├── js/
│   │   └── xml/
├── tests/
├── data/
├── __manifest__.py
└── README.md



