# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = 'account.move'

    last_payment = fields.Date(string="Last Payment", compute='_compute_last_payment', store=True,
        help="Date of the most recent payment reconciled against this invoice.")

    @api.depends('line_ids.matched_debit_ids', 'line_ids.matched_credit_ids',
                 'line_ids.matched_debit_ids.amount', 'line_ids.matched_credit_ids.amount')
    def _compute_last_payment(self):
        for move in self:
            payments = move._ach_reconciled_payments()
            dates = [d for d in payments.mapped('date') if d]
            move.last_payment = max(dates) if dates else False

    def _ach_reconciled_payments(self):
        """Return the account.payment recordset reconciled against this invoice.

        account.move.reconciled_payment_ids only exists from Odoo 18.0 onward, so this
        is derived directly from the reconciliation tables (account.partial.reconcile via
        matched_debit_ids/matched_credit_ids on the receivable/payable lines) to stay
        portable across 16.0-19.0.
        """
        self.ensure_one()
        receivable_lines = self.line_ids.filtered(lambda l: l.account_id.reconcile)
        partials = receivable_lines.matched_debit_ids | receivable_lines.matched_credit_ids
        other_lines = (partials.mapped('debit_move_id') | partials.mapped('credit_move_id')) - receivable_lines
        if not other_lines:
            return self.env['account.payment']
        return self.env['account.payment'].search([('move_id', 'in', other_lines.move_id.ids)])
