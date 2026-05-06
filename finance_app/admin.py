from django.contrib import admin
from .models import BankTransaction, InternalLedgerEntry, NormalizedLedger, ReconciliationResult


@admin.register(BankTransaction)
class BankTransactionAdmin(admin.ModelAdmin):
    list_display = ['date', 'narration', 'amount', 'type', 'is_duplicate', 'created_at']
    list_filter = ['type', 'is_duplicate', 'date']
    search_fields = ['narration']
    ordering = ['-date']


@admin.register(InternalLedgerEntry)
class InternalLedgerAdmin(admin.ModelAdmin):
    list_display = ['date', 'description', 'amount', 'category', 'is_duplicate', 'created_at']
    list_filter = ['category', 'is_duplicate', 'date']
    search_fields = ['description']
    ordering = ['-date']


@admin.register(NormalizedLedger)
class NormalizedLedgerAdmin(admin.ModelAdmin):
    list_display = ['date', 'description', 'amount', 'category', 'source', 'reconciliation_status']
    list_filter = ['source', 'reconciliation_status', 'category']
    search_fields = ['description']
    ordering = ['-date']


@admin.register(ReconciliationResult)
class ReconciliationResultAdmin(admin.ModelAdmin):
    list_display = ['is_matched', 'match_score', 'date_diff', 'bank_transaction', 'internal_entry', 'reconciled_at']
    list_filter = ['is_matched']
    ordering = ['-reconciled_at']
