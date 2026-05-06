"""
Finance App Models
- BankTransaction: raw bank statement data
- InternalLedgerEntry: raw internal ledger data
- NormalizedLedger: unified, reconciled ledger
- ReconciliationResult: matched/unmatched pairs
"""
from django.db import models


class BankTransaction(models.Model):
    """Raw bank statement transaction"""
    date = models.DateField()
    narration = models.CharField(max_length=500)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    type = models.CharField(max_length=10, choices=[('credit', 'Credit'), ('debit', 'Debit')])
    created_at = models.DateTimeField(auto_now_add=True)
    is_duplicate = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']
        indexes = [models.Index(fields=['date', 'amount'])]

    def __str__(self):
        return f"{self.date} | {self.narration} | {self.type} ₹{self.amount}"


class InternalLedgerEntry(models.Model):
    """Raw internal ledger entry"""
    date = models.DateField()
    description = models.CharField(max_length=500)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    category = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    is_duplicate = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']
        indexes = [models.Index(fields=['date', 'amount'])]

    def __str__(self):
        return f"{self.date} | {self.description} | {self.category} ₹{self.amount}"


class NormalizedLedger(models.Model):
    """Unified normalized ledger combining bank + internal data"""

    SOURCE_CHOICES = [('bank', 'Bank'), ('internal', 'Internal')]
    STATUS_CHOICES = [
        ('matched', 'Matched'),
        ('unmatched_bank', 'Unmatched (Bank)'),
        ('unmatched_internal', 'Unmatched (Internal)'),
    ]

    date = models.DateField()
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    category = models.CharField(max_length=100, blank=True)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES)
    reconciliation_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unmatched_bank')
    description = models.CharField(max_length=500, blank=True)
    transaction_type = models.CharField(max_length=10, blank=True)  # credit/debit
    bank_transaction = models.ForeignKey(BankTransaction, null=True, blank=True, on_delete=models.SET_NULL)
    internal_entry = models.ForeignKey(InternalLedgerEntry, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.date} | {self.source} | {self.reconciliation_status} | ₹{self.amount}"


class ReconciliationResult(models.Model):
    """Stores match results between bank and internal entries"""
    bank_transaction = models.ForeignKey(BankTransaction, null=True, blank=True, on_delete=models.SET_NULL, related_name='reconciliations')
    internal_entry = models.ForeignKey(InternalLedgerEntry, null=True, blank=True, on_delete=models.SET_NULL, related_name='reconciliations')
    is_matched = models.BooleanField(default=False)
    match_score = models.FloatField(default=0.0)  # fuzzy match score 0-100
    date_diff = models.IntegerField(default=0)    # days difference
    reconciled_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-reconciled_at']

    def __str__(self):
        status = "✅ Matched" if self.is_matched else "❌ Unmatched"
        return f"{status} | Score: {self.match_score:.1f}%"
