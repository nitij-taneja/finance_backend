"""
Finance Serializers
"""

from rest_framework import serializers
from users.serializers import UserReadSerializer
from .models import Transaction, TransactionType, Category


class TransactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Transaction
        fields = ['id', 'amount', 'type', 'category', 'date', 'notes']
        read_only_fields = ['id']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Amount must be greater than zero.')
        return value


class TransactionReadSerializer(serializers.ModelSerializer):
    created_by = UserReadSerializer(read_only=True)
    type_display     = serializers.CharField(source='get_type_display', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model  = Transaction
        fields = [
            'id', 'amount', 'type', 'type_display',
            'category', 'category_display', 'date', 'notes',
            'created_by', 'created_at', 'updated_at',
        ]


class TransactionUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Transaction
        fields = ['amount', 'type', 'category', 'date', 'notes']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Amount must be greater than zero.')
        return value
