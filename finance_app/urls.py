from django.urls import path
from . import views

urlpatterns = [
    # Data Ingestion
    path('api/upload/bank/', views.upload_bank_statement, name='upload-bank'),
    path('api/upload/ledger/', views.upload_internal_ledger, name='upload-ledger'),

    # Reconciliation
    path('api/reconcile/', views.trigger_reconciliation, name='reconcile'),

    # Core APIs
    path('api/summary/', views.summary, name='summary'),
    path('api/reconciliation/', views.reconciliation_list, name='reconciliation'),
    path('api/category-breakdown/', views.category_breakdown, name='category-breakdown'),
    path('api/ledger/', views.ledger_list, name='ledger'),

    # Export
    path('api/export/csv/', views.export_csv, name='export-csv'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('', views.dashboard, name='home'),
]
