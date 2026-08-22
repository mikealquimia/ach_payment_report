# -*- coding: utf-8 -*-

from odoo import models, fields


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    payment_date_real = fields.Date(string="Date document",
        help="Real/physical date of the payment document (deposit slip, check, "
             "transfer receipt...), which can differ from the accounting date.")
