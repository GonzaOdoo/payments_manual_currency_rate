from odoo import api, fields, models


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    custom_currency_rate = fields.Float(
        string="Tasa de cambio",
        digits=(12, 6),
    )

    @api.onchange("currency_id", "company_id")
    def _onchange_currency_id(self):
        for wizard in self:
            if (
                not wizard.currency_id
                or wizard.currency_id == wizard.company_currency_id
            ):
                wizard.custom_currency_rate = 0.0
                continue

            rate = self.env["res.currency.rate"].search(
                [
                    ("currency_id", "=", wizard.currency_id.id),
                    ("company_id", "=", wizard.company_id.id),
                ],
                order="name desc",
                limit=1,
            )

            wizard.custom_currency_rate = (
                rate.inverse_company_rate if rate else 0.0
            )

    def _create_payment_vals_from_wizard(self, batch_result):
        vals = super()._create_payment_vals_from_wizard(batch_result)

        vals["custom_currency_rate"] = self.custom_currency_rate

        return vals