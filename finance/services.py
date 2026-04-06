"""
Finance Services — business logic layer, separate from views.

This keeps views thin and logic testable.
"""

from decimal import Decimal
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth, TruncWeek
from .models import Transaction, TransactionType


class DashboardService:
    """Computes aggregated summaries for the dashboard."""

    @staticmethod
    def get_base_queryset(user):
        """
        ReBAC: Admin sees all records.
        Analyst/Viewer sees only records they created.
        """
        from users.models import UserRole
        qs = Transaction.objects.filter(is_deleted=False)
        if user.role == UserRole.ADMIN:
            return qs
        return qs.filter(created_by=user)

    @staticmethod
    def get_totals(qs):
        totals = qs.aggregate(
            total_income  = Sum('amount', filter=Q(type=TransactionType.INCOME)),
            total_expense = Sum('amount', filter=Q(type=TransactionType.EXPENSE)),
            total_records = Count('id'),
        )
        income  = totals['total_income']  or Decimal('0')
        expense = totals['total_expense'] or Decimal('0')
        return {
            'total_income':   income,
            'total_expense':  expense,
            'net_balance':    income - expense,
            'total_records':  totals['total_records'],
        }

    @staticmethod
    def get_category_breakdown(qs):
        return list(
            qs.values('category', 'type')
              .annotate(total=Sum('amount'), count=Count('id'))
              .order_by('-total')
        )

    @staticmethod
    def get_monthly_trend(qs, months=6):
        return list(
            qs.annotate(month=TruncMonth('date'))
              .values('month', 'type')
              .annotate(total=Sum('amount'), count=Count('id'))
              .order_by('month')
        )

    @staticmethod
    def get_weekly_trend(qs, weeks=8):
        return list(
            qs.annotate(week=TruncWeek('date'))
              .values('week', 'type')
              .annotate(total=Sum('amount'), count=Count('id'))
              .order_by('week')
        )

    @staticmethod
    def get_recent_transactions(qs, limit=10):
        from finance.serializers import TransactionReadSerializer
        recent = qs.select_related('created_by').order_by('-date', '-created_at')[:limit]
        return TransactionReadSerializer(recent, many=True).data
