# FinLedger — Finance Data Automation & Dashboard

A full-stack Django-based finance reconciliation system with REST APIs, automated categorization, background jobs, and an interactive dashboard.

---

## 🏗️ Architecture

```
finance_automation/
├── finance_project/         # Django project config
│   ├── settings.py          # Settings (SQLite dev / PostgreSQL prod)
│   ├── urls.py              # Root URL routing
│   ├── celery.py            # Celery app config
│   └── wsgi.py
├── finance_app/             # Main app
│   ├── models.py            # 4 DB models
│   ├── views.py             # REST API views
│   ├── serializers.py       # DRF serializers
│   ├── reconciliation.py    # Reconciliation engine + auto-categorizer
│   ├── tasks.py             # Celery background tasks
│   ├── admin.py             # Django admin config
│   └── templates/
│       └── finance_app/
│           └── dashboard.html   # Interactive dashboard
├── sample_data/
│   ├── bank_statement.csv
│   └── internal_ledger.csv
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## ⚡ Quick Start (Local)

```bash
# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start server
python manage.py runserver
```

Open http://localhost:8000 -> Dashboard  
Open http://localhost:8000/admin -> Django Admin

---

## 🐳 Docker Setup

```bash
# Build and start all services
docker-compose up --build

# Access at http://localhost:8000
```

Services started:
- `web`        -> Django app (port 8000)
- `db`         -> PostgreSQL 15 (port 5432)
- `redis`      -> Redis 7 (port 6379)
- `celery`     -> Background worker
- `celery-beat`-> Scheduled tasks (daily reconciliation)

---

## 📂 CSV Format

### bank_statement.csv
| date       | narration           | amount | type   |
|------------|---------------------|--------|--------|
| 2024-01-01 | Salary Credit ACME  | 85000  | credit |
| 2024-01-02 | Swiggy Food Order   | 450    | debit  |

### internal_ledger.csv
| date       | description         | amount | category |
|------------|---------------------|--------|----------|
| 2024-01-01 | ACME Monthly Salary | 85000  | Income   |
| 2024-01-02 | Swiggy Dinner       | 450    | Food     |

---

## 🔌 REST APIs

| Method | Endpoint                  | Description                              |
|--------|---------------------------|------------------------------------------|
| POST   | `/api/upload/bank/`       | Upload bank_statement.csv                |
| POST   | `/api/upload/ledger/`     | Upload internal_ledger.csv               |
| POST   | `/api/reconcile/`         | Run reconciliation engine                |
| GET    | `/api/summary/`           | Total credits, debits, unmatched amount  |
| GET    | `/api/reconciliation/`    | Matched/unmatched transaction pairs      |
| GET    | `/api/category-breakdown/`| Expenses grouped by category             |
| GET    | `/api/ledger/`            | Full normalized ledger (filterable)      |
| GET    | `/api/export/csv/`        | Export ledger as CSV                     |
| GET    | `/dashboard/`             | Interactive HTML dashboard               |

### Example: Upload bank statement
```bash
curl -X POST http://localhost:8000/api/upload/bank/ \
  -F "file=@sample_data/bank_statement.csv"
```

### Example: Run reconciliation
```bash
curl -X POST http://localhost:8000/api/reconcile/
```

### Example: Get summary
```bash
curl http://localhost:8000/api/summary/
# {
#   "total_credits": 113000,
#   "total_debits": 25787,
#   "net_balance": 87213,
#   "unmatched_amount": ...,
#   ...
# }
```

### Example: Filter ledger
```bash
curl "http://localhost:8000/api/ledger/?status=matched&source=bank&category=Food"
```

---

## 🔁 Reconciliation Logic

**Matching Rules (all 3 must pass):**
1. Amount must match exactly
2. Date difference ≤ 2 days
3. Fuzzy string similarity on narration/description ≥ 60%

**Engine uses:** `fuzzywuzzy.token_set_ratio` — handles word order differences, partial matches, abbreviations.

**Output:**
- `matched` — pairs confirmed across both sources
- `unmatched_bank` — bank entries with no internal match
- `unmatched_internal` — internal entries with no bank match

---

## 🏷️ Auto-Categorization Rules

Keywords trigger automatic category assignment:

| Category      | Keywords                                    |
|---------------|---------------------------------------------|
| Food          | swiggy, zomato, restaurant, cafe, ...       |
| Transport     | uber, ola, petrol, metro, irctc, ...        |
| Shopping      | amazon, flipkart, myntra, ...               |
| Entertainment | netflix, hotstar, spotify, prime, ...       |
| Utilities     | electricity, jio, airtel, mseb, act, ...    |
| Health        | apollo, gym, hospital, pharmacy, ...        |
| Income        | salary, dividend, freelance, bonus, ...     |
| Investment    | sip, mutual fund, zerodha, groww, ...       |

---

## 📊 Dashboard Features

- **KPI Cards** — Total credits, debits, net balance, unmatched amount
- **Pie Chart** — Expense breakdown by category
- **Line Chart** — Daily cashflow trend (credits vs debits)
- **Doughnut** — Reconciliation status (matched vs unmatched)
- **Bar Chart** — Top categories horizontal bar
- **Reconciliation Table** — Filterable matched/unmatched pairs with fuzzy scores
- **Normalized Ledger** — Full ledger with status/source/category filters
- **CSV Upload** — Upload directly from browser
- **CSV Export** — Download full ledger

---

## ⚙️ Background Jobs (Celery)

```python
# Run reconciliation task manually
from finance_app.tasks import auto_reconcile
auto_reconcile.delay()

# Schedule via Celery Beat — add in Django Admin > Periodic Tasks
# Task: finance_app.tasks.auto_reconcile
# Schedule: crontab(hour=0, minute=0)  # Daily at midnight
```

---

## 🗄️ Database Models

### BankTransaction
`date | narration | amount | type | is_duplicate | created_at`

### InternalLedgerEntry
`date | description | amount | category | is_duplicate | created_at`

### NormalizedLedger
`date | amount | category | source | reconciliation_status | description | transaction_type`

### ReconciliationResult
`bank_transaction | internal_entry | is_matched | match_score | date_diff | notes`

---

## 🔐 Admin Access

- URL: `http://localhost:8000/admin/`
- Username: `admin`
- Password: `admin123` (change in production!)
