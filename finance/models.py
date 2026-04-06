"""
Finance App - Models

TransactionType: income / expense
Category: predefined (extensible)
Transaction: the core financial record
"""

import uuid
from django.db import models
from django.utils import timezone
from django.conf import settings


class TransactionType(models.TextChoices):
    INCOME  = 'income',  'Income'
    EXPENSE = 'expense', 'Expense'


class Category(models.TextChoices):
    SALARY      = 'salary',      'Salary'
    FREELANCE   = 'freelance',   'Freelance'
    INVESTMENT  = 'investment',  'Investment'
    RENT        = 'rent',        'Rent'
    UTILITIES   = 'utilities',   'Utilities'
    GROCERIES   = 'groceries',   'Groceries'
    TRANSPORT   = 'transport',   'Transport'
    HEALTHCARE  = 'healthcare',  'Healthcare'
    EDUCATION   = 'education',   'Education'
    ENTERTAINMENT = 'entertainment', 'Entertainment'
    TAXES       = 'taxes',       'Taxes'
    OTHER       = 'other',       'Other'


class Transaction(models.Model):
    """
    Core financial record.
    created_by tracks ownership for ReBAC object-level permission checks.
    """

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    amount      = models.DecimalField(max_digits=15, decimal_places=2)
    type        = models.CharField(max_length=10, choices=TransactionType.choices)
    category    = models.CharField(max_length=30, choices=Category.choices, default=Category.OTHER)
    date        = models.DateField()
    notes       = models.TextField(blank=True, default='')
    is_deleted  = models.BooleanField(default=False, db_index=True)  # soft delete

    created_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='transactions',
        db_index=True,
    )
    created_at  = models.DateTimeField(default=timezone.now)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions'
        ordering = ['-date', '-created_at']
        indexes  = [
            models.Index(fields=['type', 'is_deleted']),
            models.Index(fields=['category', 'is_deleted']),
            models.Index(fields=['date', 'is_deleted']),
            models.Index(fields=['created_by', 'is_deleted']),
        ]

    def __str__(self):
        return f"[{self.type.upper()}] {self.category} — {self.amount} on {self.date}"

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=['is_deleted'])
