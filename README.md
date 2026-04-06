# Finance Dashboard Backend

A production-structured Django REST API for a multi-role finance dashboard system.  
Built with **Python 3 · Django 6 · Django REST Framework · JWT Auth · SQLite**.

---

## Architecture Overview

```
finance_backend/          ← Django project root
├── finance_backend/      ← Project config (settings, urls, exception handler)
├── users/                ← Custom user model, auth views, user management
├── finance/              ← Transactions CRUD, dashboard services, filters
└── permissions/          ← ReBAC permission classes (role + ownership based)
```

### Design Decisions

**ReBAC over flat RBAC**  
Permissions are modelled as *relationships* between users and resources, not just role-to-permission mappings.  
- An **Admin** can read/write all records system-wide.  
- An **Analyst** or **Viewer** can only see records *they created* (ownership relationship).  
This is enforced in `DashboardService.get_base_queryset()` and object-level permission classes in `permissions/permissions.py`.

**Service Layer**  
Business logic (dashboard aggregations, queryset scoping) lives in `finance/services.py`, not in views. Views stay thin — they only handle HTTP concerns.

**Soft Delete**  
Transactions are never hard-deleted. `is_deleted=True` hides them from all queries. This preserves audit history.

**Custom Exception Handler**  
All errors return a consistent envelope:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "amount: Amount must be greater than zero.",
    "details": { ... }
  }
}
```

**UUID Primary Keys**  
Both `User` and `Transaction` use UUID PKs — no sequential ID enumeration attacks.

---

## Quick Start

```bash
# 1. Clone and enter the project
cd finance_backend

# 2. Install dependencies
pip install django djangorestframework djangorestframework-simplejwt django-filter

# 3. Run migrations
python manage.py migrate

# 4. Seed demo data (creates 3 users + 60 transactions)
python manage.py seed_data

# 5. Start the server
python manage.py runserver
```

---

## Demo Credentials

| Email | Password | Role |
|---|---|---|
| admin@finance.dev | Admin@1234 | Admin |
| analyst@finance.dev | Analyst@1234 | Analyst |
| viewer@finance.dev | Viewer@1234 | Viewer |

---

## API Reference

### Authentication

All protected endpoints require:  
`Authorization: Bearer <access_token>`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login/` | Login → returns JWT tokens |
| POST | `/api/auth/token/refresh/` | Refresh access token |

**Login example:**
```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@finance.dev","password":"Admin@1234"}'
```

---

### Users

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/api/users/me/` | All | Own profile |
| PATCH | `/api/users/me/` | All | Update own name |
| GET | `/api/users/` | Admin | List all users |
| POST | `/api/users/` | Admin | Create user |
| GET | `/api/users/{id}/` | Admin / Self | Get user |
| PATCH | `/api/users/{id}/` | Admin | Update role/status |
| DELETE | `/api/users/{id}/` | Admin | Deactivate user (soft) |
| POST | `/api/users/{id}/change-password/` | Self / Admin | Change password |

**Query params for GET /api/users/:**  
`?role=admin|analyst|viewer` `?is_active=true|false` `?search=name`

---

### Transactions

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/api/transactions/` | All (scoped) | List transactions |
| POST | `/api/transactions/` | Admin | Create transaction |
| GET | `/api/transactions/{id}/` | All (scoped) | Get transaction |
| PATCH | `/api/transactions/{id}/` | Admin | Update transaction |
| DELETE | `/api/transactions/{id}/` | Admin | Soft delete |

**Scoping:** Admins see all. Analysts and Viewers see only their own records.

**Filter params:**
```
?type=income|expense
?category=salary|freelance|investment|rent|utilities|groceries|transport|healthcare|education|entertainment|taxes|other
?date_from=YYYY-MM-DD
?date_to=YYYY-MM-DD
?amount_min=1000
?amount_max=50000
?search=notes text
?ordering=-date|amount|-created_at
?page=1
```

**Create example:**
```bash
curl -X POST http://localhost:8000/api/transactions/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 75000.00,
    "type": "income",
    "category": "salary",
    "date": "2026-04-01",
    "notes": "April salary"
  }'
```

---

### Dashboard

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/api/dashboard/summary/` | All | Totals: income, expense, net balance |
| GET | `/api/dashboard/category-breakdown/` | Analyst + Admin | Per-category totals |
| GET | `/api/dashboard/trends/monthly/` | Analyst + Admin | Monthly income/expense trend |
| GET | `/api/dashboard/trends/weekly/` | Analyst + Admin | Weekly trend |
| GET | `/api/dashboard/recent/` | All | Last 10 transactions |

**Summary response:**
```json
{
  "success": true,
  "data": {
    "total_income": 864128.62,
    "total_expense": 893747.49,
    "net_balance": -29618.87,
    "total_records": 60
  }
}
```

---

## Access Control Matrix

| Action | Viewer | Analyst | Admin |
|---|---|---|---|
| Login | ✅ | ✅ | ✅ |
| View own profile | ✅ | ✅ | ✅ |
| View dashboard summary | ✅ | ✅ | ✅ |
| View recent transactions | ✅ | ✅ | ✅ |
| View category breakdown | ❌ | ✅ | ✅ |
| View monthly/weekly trends | ❌ | ✅ | ✅ |
| List transactions | ✅ (own) | ✅ (own) | ✅ (all) |
| Create transaction | ❌ | ❌ | ✅ |
| Update transaction | ❌ | ❌ | ✅ |
| Delete transaction | ❌ | ❌ | ✅ |
| List all users | ❌ | ❌ | ✅ |
| Create/update/deactivate users | ❌ | ❌ | ✅ |

---

## Response Format

All responses follow this envelope:

**Success:**
```json
{
  "success": true,
  "message": "Transaction created.",
  "data": { ... }
}
```

**Error:**
```json
{
  "success": false,
  "error": {
    "code": "FORBIDDEN",
    "message": "Only Admins can create, update, or delete financial records.",
    "details": { ... }
  }
}
```

---

## Key Files

| File | Purpose |
|---|---|
| `permissions/permissions.py` | All ReBAC permission classes |
| `finance/services.py` | Dashboard aggregation logic (service layer) |
| `finance/filters.py` | Rich query-param filtering |
| `finance_backend/exceptions.py` | Global structured error handler |
| `finance/management/commands/seed_data.py` | Demo data seeder |

---

## Assumptions

1. **SQLite** is used for simplicity. Swap to PostgreSQL in `settings.py` `DATABASES` for production.
2. **Soft delete** is implemented on transactions. No hard deletes — audit trail is preserved.
3. **Analyst/Viewer data scoping** is by `created_by`. In a multi-tenant scenario, this would extend to a `workspace` or `organization` relationship.
4. **Password change** requires the old password for self-service, but Admins can reset any user's password directly.
5. **Category list** is a fixed enum. It can be moved to a database model for full extensibility.

---

## Upgrading / Scaling Paths

- **Database**: Replace SQLite with PostgreSQL — just change `DATABASES` in settings. No code changes needed.
- **Caching**: Wrap `DashboardService` methods with `django.core.cache` for summary endpoints.
- **Rate limiting**: Add `django-ratelimit` middleware per endpoint.
- **Async**: Migrate to Django ASGI + async views for high-concurrency endpoints.
- **Multi-tenancy**: Add an `Organization` model and attach users + transactions to it — the ReBAC pattern in `get_base_queryset` extends naturally.
