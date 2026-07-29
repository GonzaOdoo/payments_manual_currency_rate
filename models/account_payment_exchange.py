from odoo import api, fields, models
import logging

_logger = logging.getLogger(__name__)
class AccountPayment(models.Model):
    _inherit = 'account.payment'

    custom_currency_rate = fields.Float(
        string='Custom Exchange Rate',
        digits=(12, 6),
        help='Manually update the exchange rate for this payment.',
    )
    forced_company_amount = fields.Monetary(
        string="Monto en Moneda Compañía",
        currency_field="company_currency_id",
        compute="_compute_forced_company_amount",
    )
    @api.model
    def _get_trigger_fields_to_synchronize(self):
        res = super()._get_trigger_fields_to_synchronize()
    
        return res + (
            "custom_currency_rate",
        )

    @api.depends("amount", "currency_id", "company_currency_id", "custom_currency_rate")
    def _compute_forced_company_amount(self):
        for payment in self:
            if payment.currency_id == payment.company_currency_id:
                payment.forced_company_amount = payment.amount
            elif payment.custom_currency_rate:
                payment.forced_company_amount = (
                    payment.amount * payment.custom_currency_rate
                )
            else:
                payment.forced_company_amount = 0.0

    @api.onchange('currency_id')
    def _onchange_currency_id(self):
        """
        Update the custom exchange rate to the latest inverse_company_rate when the currency changes.
        """
        if self.currency_id and self.company_id:
            latest_rate = self.env['res.currency.rate'].search([
                ('currency_id', '=', self.currency_id.id),
                ('company_id', '=', self.company_id.id)
            ], order='name desc', limit=1)
            self.custom_currency_rate = latest_rate.inverse_company_rate if latest_rate else 0.0

    def _prepare_move_lines_per_type(self, write_off_line_vals=None, force_balance=None):
        self.ensure_one()
        _logger.info("Prepare move lines!")
        if (
            self.currency_id != self.company_currency_id
            and self.custom_currency_rate
        ):
            force_balance = abs(self.amount * self.custom_currency_rate)
    
            # Mantener el signo correcto según el tipo de pago
            if self.payment_type == 'outbound':
                force_balance *= -1
    
        return super()._prepare_move_lines_per_type(
            write_off_line_vals=write_off_line_vals,
            force_balance=force_balance,
        )

    def post(self):
        """
        Ensure the custom currency rate is applied before posting.
        """
        for payment in self:
            if payment.currency_id and payment.custom_currency_rate:
                return super(AccountPayment, self).post()
        return super(AccountPayment, self).post()
