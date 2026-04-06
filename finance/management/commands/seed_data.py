"""
Management command to seed demo data for testing.
Usage: python manage.py seed_data
"""

import random
from decimal import Decimal
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from users.models import User, UserRole
from finance.models import Transaction, TransactionType, Category


class Command(BaseCommand):
    help = 'Seed the database with demo users and transactions'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding data...')

        # Create users
        admin, _ = User.objects.get_or_create(
            email='admin@finance.dev',
            defaults={
                'first_name': 'Super', 'last_name': 'Admin',
                'role': UserRole.ADMIN, 'is_staff': True, 'is_superuser': True,
            }
        )
        admin.set_password('Admin@1234')
        admin.save()

        analyst, _ = User.objects.get_or_create(
            email='analyst@finance.dev',
            defaults={'first_name': 'Ana', 'last_name': 'Lyst', 'role': UserRole.ANALYST}
        )
        analyst.set_password('Analyst@1234')
        analyst.save()

        viewer, _ = User.objects.get_or_create(
            email='viewer@finance.dev',
            defaults={'first_name': 'View', 'last_name': 'Only', 'role': UserRole.VIEWER}
        )
        viewer.set_password('Viewer@1234')
        viewer.save()

        self.stdout.write(self.style.SUCCESS('Users created'))

        # Create transactions
        income_cats  = [Category.SALARY, Category.FREELANCE, Category.INVESTMENT]
        expense_cats = [Category.RENT, Category.UTILITIES, Category.GROCERIES,
                        Category.TRANSPORT, Category.HEALTHCARE, Category.ENTERTAINMENT, Category.TAXES]
        today = date.today()

        Transaction.objects.all().delete()

        for i in range(60):
            tx_type  = random.choice([TransactionType.INCOME, TransactionType.EXPENSE])
            category = random.choice(income_cats if tx_type == TransactionType.INCOME else expense_cats)
            Transaction.objects.create(
                amount     = Decimal(str(round(random.uniform(100, 50000), 2))),
                type       = tx_type,
                category   = category,
                date       = today - timedelta(days=random.randint(0, 180)),
                notes      = f'Demo transaction {i+1}',
                created_by = random.choice([admin, analyst]),
            )

        self.stdout.write(self.style.SUCCESS('60 transactions seeded'))
        self.stdout.write('\nDemo credentials:')
        self.stdout.write('  admin@finance.dev    / Admin@1234   (Admin)')
        self.stdout.write('  analyst@finance.dev  / Analyst@1234 (Analyst)')
        self.stdout.write('  viewer@finance.dev   / Viewer@1234  (Viewer)')
