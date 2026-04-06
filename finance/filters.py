"""
Finance Filters — supports rich query param filtering on transactions.
"""

import django_filters
from .models import Transaction, TransactionType, Category


class TransactionFilter(django_filters.FilterSet):
    # Date range
    date_from = django_filters.DateFilter(field_name='date', lookup_expr='gte')
    date_to   = django_filters.DateFilter(field_name='date', lookup_expr='lte')

    # Amount range
    amount_min = django_filters.NumberFilter(field_name='amount', lookup_expr='gte')
    amount_max = django_filters.NumberFilter(field_name='amount', lookup_expr='lte')

    # Exact matches
    type     = django_filters.ChoiceFilter(choices=TransactionType.choices)
    category = django_filters.ChoiceFilter(choices=Category.choices)

    class Meta:
        model  = Transaction
        fields = ['type', 'category', 'date_from', 'date_to', 'amount_min', 'amount_max']
