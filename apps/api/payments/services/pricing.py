"""Реэкспорт расчёта цены.

Сама логика переехала в catalog.pricing: её читают ещё каталожные сериализаторы
и сертификаты, а импортировать payments из catalog нельзя — получился бы цикл.
Модуль оставлен, чтобы не переписывать вызовы по всему payments.
"""

from catalog.pricing import compute_amount_gel, compute_promo_factor

__all__ = ["compute_amount_gel", "compute_promo_factor"]
