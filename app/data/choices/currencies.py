from django.db import models
from django.utils.translation import gettext_lazy as _
from iso4217 import Currency


class Currencies(models.TextChoices):
    """Currently supported currencies.

    Choices:
        KES: Kenyan Shilling
        ETB: Ethiopian Birr
        USD: United States Dollar
        GBP: British Pound
        EUR: Euro
        CNY: Chinese Yuan
    """

    # Kenya
    KES = Currency.kes.code, _(Currency.kes.currency_name)
    # Ethiopia
    ETB = Currency.etb.code, _(Currency.etb.currency_name)
    # USA
    USD = Currency.usd.code, _(Currency.usd.currency_name)
    # UK
    GBP = Currency.gbp.code, _(Currency.gbp.currency_name)
    # Europe
    EUR = Currency.eur.code, _(Currency.eur.currency_name)
    # China
    CNY = Currency.cny.code, _(Currency.cny.currency_name)
