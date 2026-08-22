# -*- coding: utf-8 -*-

from odoo import models, fields


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    ret_ext = fields.Boolean(string="Ret/Ext",
        help="Mark this journal as a withholding/retention journal. Payments booked "
             "through it are reported separately (as retention) instead of as a "
             "regular payment in the Payment Sales Report.")
