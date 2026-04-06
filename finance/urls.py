from django.urls import path
from .views import (
    TransactionListCreateView, TransactionDetailView,
    DashboardSummaryView, CategoryBreakdownView,
    MonthlyTrendView, WeeklyTrendView, RecentTransactionsView,
)

urlpatterns = [
    # Transactions
    path('transactions/', TransactionListCreateView.as_view(), name='transaction-list-create'),
    path('transactions/<uuid:id>/', TransactionDetailView.as_view(), name='transaction-detail'),

    # Dashboard
    path('dashboard/summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
    path('dashboard/category-breakdown/', CategoryBreakdownView.as_view(), name='dashboard-category'),
    path('dashboard/trends/monthly/', MonthlyTrendView.as_view(), name='dashboard-monthly'),
    path('dashboard/trends/weekly/', WeeklyTrendView.as_view(), name='dashboard-weekly'),
    path('dashboard/recent/', RecentTransactionsView.as_view(), name='dashboard-recent'),
]
