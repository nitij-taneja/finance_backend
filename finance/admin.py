from django.contrib import admin
from .models import Transaction

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ['id', 'type', 'category', 'amount', 'date', 'created_by', 'is_deleted']
    list_filter   = ['type', 'category', 'is_deleted']
    search_fields = ['notes', 'created_by__email']
    ordering      = ['-date']
    readonly_fields = ['created_at', 'updated_at']
