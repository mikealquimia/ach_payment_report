# -*- coding: utf-8 -*-

from datetime import datetime, time

from odoo import models, fields, api


class CashSale(models.TransientModel):
    _name = 'cash.sale'
    _description = 'Cash Sale'

    name = fields.Char(string='Cash Sale')
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    journal_ids = fields.Many2many('account.journal', string="Journal",
        domain=[('type', '=', 'sale')], required=True,
        help="Sales journals to include in the report (customer invoice journals).")
    company_id = fields.Many2one('res.company', string="Company",
        default=lambda self: self.env.company)

    def get_pdf(self):
        self.ensure_one()
        return self.env.ref('ach_payment_report.action_pdf_cash_sale').report_action(self)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _day_bounds(date):
        return datetime.combine(date, time.min), datetime.combine(date, time.max)

    def _invoices_of_journals(self, extra_domain=None):
        domain = [
            ('move_type', 'in', ('out_invoice', 'out_refund')),
            ('state', '=', 'posted'),
            ('journal_id', 'in', self.journal_ids.ids),
        ]
        if extra_domain:
            domain += extra_domain
        return self.env['account.move'].search(domain)

    def _sale_orders_of_invoice(self, invoice, before_date):
        """Sale orders linked to this invoice, confirmed before ``before_date``."""
        orders = invoice.line_ids.sale_line_ids.order_id
        return orders.filtered(lambda so: so.date_order and so.date_order.date() < before_date)

    def _payment_breakdown(self, invoice, date):
        """Split the payments reconciled to ``invoice`` on ``date`` between regular
        payments and withholding/retention ("Ret/Ext") journal payments."""
        payment_amount = 0.0
        ret_ext = 0.0
        journals = []
        payment_dates = []
        payments = invoice._ach_reconciled_payments().filtered(lambda p: p.date == date)
        for pay in payments:
            if pay.journal_id.ret_ext:
                ret_ext += pay.amount
            else:
                payment_amount += pay.amount
                journals.append(pay.journal_id.name)
            real_date = pay.payment_date_real or pay.date
            if real_date:
                payment_dates.append(real_date.strftime('%d-%m-%y'))
        return payment_amount, ret_ext, journals, payment_dates

    # ------------------------------------------------------------------
    # Report sections
    # ------------------------------------------------------------------
    def sale_day_lines(self, date):
        """Sales confirmed on ``date``: sale amount vs. advances/payments received."""
        so_day_lines = []
        date_start, date_stop = self._day_bounds(date)
        orders = self.env['sale.order'].search([
            ('state', '=', 'sale'),
            ('date_order', '>=', date_start),
            ('date_order', '<=', date_stop),
        ])
        for so in orders:
            invoices = so.invoice_ids.filtered(
                lambda m: m.state == 'posted' and m.journal_id in self.journal_ids)

            advances_today = self.env['account.payment'].search([
                ('sale_id', '=', so.id),
                ('state_sale_invoice', '=', 'no_add'),
                ('date', '=', date),
            ])
            advance_amount = sum(advances_today.mapped('amount'))
            journal_names = list(advances_today.journal_id.mapped('name'))
            payment_dates = [
                (p.payment_date_real or p.date).strftime('%d-%m-%y')
                for p in advances_today if (p.payment_date_real or p.date)
            ]

            payment_invoice_amount = 0.0
            retention = 0.0
            for inv in invoices:
                inv_payment, inv_ret_ext, inv_journals, inv_dates = self._payment_breakdown(inv, date)
                payment_invoice_amount += inv_payment
                retention += inv_ret_ext
                journal_names += inv_journals
                payment_dates += inv_dates

            if not invoices and not advances_today:
                continue

            advance_total = advance_amount + payment_invoice_amount
            residual_total = so.amount_total - advance_total - retention

            so_day_lines.append({
                'name': so.name,
                'invoice': ', '.join(invoices.mapped('name')),
                'partner': so.partner_id.name,
                'amount': so.amount_total,
                'advance': advance_total,
                'residual': residual_total,
                'ext_ret': retention,
                'journal_id': ', '.join(journal_names),
                'date_payment': ', '.join(payment_dates),
            })
        return so_day_lines

    def invoice_without_payment(self, date):
        """Invoices dated ``date`` (whose sale order was confirmed a previous day)
        that still have no payment at all."""
        invoice_day_lines = []
        invoices = self._invoices_of_journals([
            ('invoice_date', '=', date),
            ('payment_state', '=', 'not_paid'),
        ])
        for inv in invoices:
            orders = self._sale_orders_of_invoice(inv, date)
            if not orders:
                continue
            invoice_day_lines.append({
                'sale_name': ', '.join(orders.mapped('name')),
                'invoice': inv.name,
                'partner': inv.partner_id.name,
                'amount_total': sum(orders.mapped('amount_total')),
                'invoice_amount': inv.amount_total_signed,
                'residual': inv.amount_residual_signed,
            })
        return invoice_day_lines

    def _invoice_paid_lines(self, date, payment_state):
        lines = []
        invoices = self._invoices_of_journals([
            ('invoice_date', '<=', date),
            ('payment_state', '=', payment_state),
        ])
        for inv in invoices:
            orders = self._sale_orders_of_invoice(inv, date)
            if not orders:
                continue
            payment_amount, ret_ext, journals, payment_dates = self._payment_breakdown(inv, date)
            if not payment_amount and not ret_ext:
                continue
            lines.append({
                'order': ', '.join(orders.mapped('name')),
                'invoice': inv.name,
                'partner': inv.partner_id.name,
                'sale_amount': sum(orders.mapped('amount_total')),
                'invoice_amount': inv.amount_total_signed,
                'payment_amount': payment_amount,
                'ret_ext': ret_ext,
                'residual': inv.amount_residual_signed,
                'journal': ', '.join(journals),
                'date_payment': ', '.join(payment_dates),
            })
        return lines

    def invoice_partial_paid(self, date):
        """Invoices partially paid, with a payment applied on ``date``."""
        return self._invoice_paid_lines(date, 'partial')

    def invoice_paid(self, date):
        """Invoices fully paid, with a payment applied on ``date``."""
        return self._invoice_paid_lines(date, 'paid')

    def journal_detail(self, date):
        """Total amount received on ``date``, grouped by the journal of the payment
        itself (not the invoice journal), for invoices in the selected sale journals."""
        detail_journal_amount = []
        invoices = self._invoices_of_journals()
        journal_totals = {}
        for inv in invoices:
            payments = inv._ach_reconciled_payments().filtered(lambda p: p.date == date)
            for pay in payments:
                journal_totals.setdefault(pay.journal_id, 0.0)
                journal_totals[pay.journal_id] += pay.amount
        for journal, amount in journal_totals.items():
            detail_journal_amount.append({
                'journal': journal.name,
                'amount': amount,
            })
        return detail_journal_amount
