"""
Finance Views

Transactions:
  GET    /api/transactions/       → list (all roles, scoped by ReBAC)
  POST   /api/transactions/       → create (admin only)
  GET    /api/transactions/{id}/  → retrieve (scoped)
  PATCH  /api/transactions/{id}/  → update (admin only)
  DELETE /api/transactions/{id}/  → soft-delete (admin only)

Dashboard:
  GET    /api/dashboard/summary/          → totals
  GET    /api/dashboard/category-breakdown/ → by category
  GET    /api/dashboard/trends/monthly/   → monthly trend
  GET    /api/dashboard/trends/weekly/    → weekly trend
  GET    /api/dashboard/recent/           → recent transactions
"""

from rest_framework import status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView

from permissions.permissions import CanWriteFinance, CanReadDashboard, IsAnyAuthenticatedUser
from .models import Transaction
from .serializers import TransactionCreateSerializer, TransactionReadSerializer, TransactionUpdateSerializer
from .filters import TransactionFilter
from .services import DashboardService
from django_filters.rest_framework import DjangoFilterBackend


def _success(data=None, message='', status_code=200):
    return Response({'success': True, 'message': message, 'data': data}, status=status_code)


class TransactionListCreateView(ListCreateAPIView):
    """
    GET  → all roles, scoped via DashboardService.get_base_queryset (ReBAC)
    POST → admin only
    """
    permission_classes = [CanWriteFinance]
    filter_backends    = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class    = TransactionFilter
    search_fields      = ['notes', 'category']
    ordering_fields    = ['date', 'amount', 'created_at']
    ordering           = ['-date']

    def get_queryset(self):
        return DashboardService.get_base_queryset(self.request.user)\
                               .select_related('created_by')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TransactionCreateSerializer
        return TransactionReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = TransactionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = serializer.save(created_by=request.user)
        return _success(
            TransactionReadSerializer(transaction).data,
            'Transaction created.',
            status.HTTP_201_CREATED,
        )

    def list(self, request, *args, **kwargs):
        qs   = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            data = TransactionReadSerializer(page, many=True).data
            return self.get_paginated_response({'success': True, 'data': data})
        return _success(TransactionReadSerializer(qs, many=True).data)


class TransactionDetailView(RetrieveUpdateDestroyAPIView):
    """
    GET    → all roles, scoped
    PATCH  → admin only
    DELETE → admin only (soft delete)
    """
    permission_classes = [CanWriteFinance]
    lookup_field = 'id'

    def get_queryset(self):
        return DashboardService.get_base_queryset(self.request.user)\
                               .select_related('created_by')

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return TransactionUpdateSerializer
        return TransactionReadSerializer

    def retrieve(self, request, *args, **kwargs):
        txn = self.get_object()
        return _success(TransactionReadSerializer(txn).data)

    def partial_update(self, request, *args, **kwargs):
        txn = self.get_object()
        serializer = TransactionUpdateSerializer(txn, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return _success(TransactionReadSerializer(txn).data, 'Transaction updated.')

    def destroy(self, request, *args, **kwargs):
        txn = self.get_object()
        txn.soft_delete()
        return _success(message='Transaction deleted.')


# ──────────────────────────────────────────────
# Dashboard Views
# ──────────────────────────────────────────────

class DashboardSummaryView(APIView):
    """GET /api/dashboard/summary/"""
    permission_classes = [CanReadDashboard]

    def get(self, request):
        qs     = DashboardService.get_base_queryset(request.user)
        totals = DashboardService.get_totals(qs)
        return _success(totals)


class CategoryBreakdownView(APIView):
    """
    GET /api/dashboard/category-breakdown/
    Analyst + Admin only (viewers get 403).
    """
    permission_classes = [CanReadDashboard]

    def get(self, request):
        from users.models import UserRole
        if request.user.role == UserRole.VIEWER:
            return Response(
                {'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Analysts and Admins only.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        qs = DashboardService.get_base_queryset(request.user)
        return _success(DashboardService.get_category_breakdown(qs))


class MonthlyTrendView(APIView):
    """GET /api/dashboard/trends/monthly/"""
    permission_classes = [CanReadDashboard]

    def get(self, request):
        from users.models import UserRole
        if request.user.role == UserRole.VIEWER:
            return Response(
                {'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Analysts and Admins only.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        qs = DashboardService.get_base_queryset(request.user)
        return _success(DashboardService.get_monthly_trend(qs))


class WeeklyTrendView(APIView):
    """GET /api/dashboard/trends/weekly/"""
    permission_classes = [CanReadDashboard]

    def get(self, request):
        from users.models import UserRole
        if request.user.role == UserRole.VIEWER:
            return Response(
                {'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Analysts and Admins only.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        qs = DashboardService.get_base_queryset(request.user)
        return _success(DashboardService.get_weekly_trend(qs))


class RecentTransactionsView(APIView):
    """GET /api/dashboard/recent/"""
    permission_classes = [CanReadDashboard]

    def get(self, request):
        qs = DashboardService.get_base_queryset(request.user)
        return _success(DashboardService.get_recent_transactions(qs))
