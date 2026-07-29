from odoo import api, fields, models
import logging

_logger = logging.getLogger(__name__)
class AccountBankStatementLine(models.Model):
    _inherit = "account.bank.statement.line"

    custom_currency_rate = fields.Float(
        string="Tasa de cambio",
        digits=(12, 6),
        help="Tasa de cambio manual que se usará para este asiento.",
        default=lambda self: self._default_custom_currency_rate(),
    )

    @api.onchange("currency_id", "company_id")
    def _onchange_foreign_currency_id(self):
        for st_line in self:
            if (
                not st_line.currency_id
                or not st_line.company_id
                or st_line.currency_id == st_line.company_id.currency_id
            ):
                st_line.custom_currency_rate = 0.0
                continue
    
            latest_rate = self.env["res.currency.rate"].search(
                [
                    ("currency_id", "=", st_line.currency_id.id),
                    ("company_id", "=", st_line.company_id.id),
                ],
                order="name desc",
                limit=1,
            )
            st_line.custom_currency_rate = (
                latest_rate.inverse_company_rate if latest_rate else 0.0
            )
            
    @api.model
    def _default_custom_currency_rate(self):
        currency = None
        company = self.env.company

        journal_id = self.env.context.get("default_journal_id")
        _logger.info(journal_id)
        if journal_id:
            journal = self.env["account.journal"].browse(journal_id)
            company = journal.company_id
            currency = journal.currency_id

        if not currency or currency == company.currency_id:
            return 0.0

        rate = self.env["res.currency.rate"].search(
            [
                ("currency_id", "=", currency.id),
                ("company_id", "=", company.id),
            ],
            order="name desc",
            limit=1,
        )

        return rate.inverse_company_rate if rate else 0.0

    def _prepare_move_line_default_vals(self, counterpart_account_id=None):
        vals = super()._prepare_move_line_default_vals(counterpart_account_id)

        self.ensure_one()

        company_currency = self.company_id.currency_id
        journal_currency = self.journal_id.currency_id or company_currency

        if (
            self.custom_currency_rate
            and journal_currency != company_currency
        ):
            company_amount = company_currency.round(
                self.amount * self.custom_currency_rate
            )

            vals[0].update({
                "debit": company_amount if company_amount > 0 else 0.0,
                "credit": -company_amount if company_amount < 0 else 0.0,
            })

            vals[1].update({
                "debit": -company_amount if company_amount < 0 else 0.0,
                "credit": company_amount if company_amount > 0 else 0.0,
            })

        return vals