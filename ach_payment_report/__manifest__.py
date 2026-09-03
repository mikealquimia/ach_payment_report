# -*- coding: utf-8 -*-
{
    # =========================================================================
    # CAMBIAR EN CADA MÓDULO NUEVO (bloque 1)
    # =========================================================================
    'name': 'ACH - Payment Sales Report',
    'summary': 'Daily report of sales, invoices and payments to date, with cash-sale and journal breakdown',
    'version': '16.0.1.0.0',
    'category': 'Sales',

    # =========================================================================
    # FIJO PARA TODOS LOS MÓDULOS DE ACH ALCHEMICAL CODE — NO TOCAR
    # =========================================================================
    'author': 'ACH Alchemical Code',
    'website': 'https://apps.odoo.com/apps/modules/browse?author=ACH%20Alchemical%20Code',
    'support': 'mikealquimia@gmail.com',
    'license': 'OPL-1',

    'price': 10.00,
    'currency': 'USD',
    'images': ['static/description/banner.png'],

    # =========================================================================
    # CAMBIAR EN CADA MÓDULO NUEVO (bloque 2)
    # =========================================================================
    'depends': [
        'base',
        'sale',
        'account',
        'sale_management',
        'ach_payment_sale',
    ],
    'data': [
        'security/ir.model.access.csv',
        'reports/report_payment_action.xml',
        'reports/report_payment.xml',
        'views/cash_sale_views.xml',
        'views/account_payment_views.xml',
        'views/account_journal_views.xml',
        'views/account_invoice_views.xml',
    ],
    'demo': [
    ],
    'assets': {
    },

    # =========================================================================
    # FIJO — NO TOCAR
    # =========================================================================
    'installable': True,
    'application': False,
    'auto_install': False,
}
