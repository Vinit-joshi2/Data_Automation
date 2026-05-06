"""
Reconciliation Engine
- Fuzzy string matching on narration/description
- Amount exact match
- Date difference ≤ 2 days
- Auto-categorization rules
- Duplicate detection
"""
import re
from datetime import timedelta
from decimal import Decimal
from fuzzywuzzy import fuzz

from .models import BankTransaction, InternalLedgerEntry, NormalizedLedger, ReconciliationResult


# ─────────────────────────────────────────────
# AUTO-CATEGORIZATION RULES
# ─────────────────────────────────────────────
CATEGORY_RULES = {
    'Food': ['swiggy', 'zomato', 'food', 'restaurant', 'dinner', 'lunch', 'breakfast', 'cafe', 'ccd', 'dominos', 'pizza', 'burger'],
    'Transport': ['uber', 'ola', 'petrol', 'fuel', 'metro', 'cab', 'rapido', 'irctc', 'train', 'bus', 'flight'],
    'Shopping': ['amazon', 'flipkart', 'myntra', 'meesho', 'ajio', 'shopping', 'mall', 'purchase'],
    'Entertainment': ['netflix', 'hotstar', 'spotify', 'prime', 'zee5', 'subscription', 'movie', 'theatre'],
    'Utilities': ['electricity', 'water', 'gas', 'internet', 'broadband', 'mobile', 'recharge', 'jio', 'airtel', 'vi', 'bsnl', 'mseb', 'act'],
    'Health': ['pharmacy', 'medicine', 'hospital', 'doctor', 'gym', 'fitness', 'apollo', 'medplus', 'cult'],
    'Groceries': ['bigbasket', 'grofers', 'blinkit', 'zepto', 'grocery', 'vegetables', 'supermarket'],
    'Income': ['salary', 'credit', 'dividend', 'freelance', 'bonus', 'advance', 'interest', 'refund'],
    'Insurance': ['lic', 'insurance', 'premium', 'policy'],
    'Investment': ['sip', 'mutual fund', 'stocks', 'zerodha', 'groww', 'nifty', 'sensex'],
    'Education': ['book', 'course', 'udemy', 'coursera', 'school', 'college', 'tuition'],
    'Transfer': ['transfer', 'neft', 'rtgs', 'imps', 'upi', 'hdfc', 'sbi', 'icici'],
}


def auto_categorize(text: str) -> str:
    """Auto-assign category based on keyword rules."""
    text_lower = text.lower()
    for category, keywords in CATEGORY_RULES.items():
        if any(kw in text_lower for kw in keywords):
            return category
    return 'Miscellaneous'


def detect_duplicates():
    """Mark duplicate bank transactions and internal entries."""
    # Bank duplicates: same date + amount + narration
    seen = {}
    for tx in BankTransaction.objects.all().order_by('created_at'):
        key = (tx.date, tx.amount, tx.narration.lower().strip())
        if key in seen:
            tx.is_duplicate = True
            tx.save()
        else:
            seen[key] = tx.id

    # Internal duplicates
    seen = {}
    for entry in InternalLedgerEntry.objects.all().order_by('created_at'):
        key = (entry.date, entry.amount, entry.description.lower().strip())
        if key in seen:
            entry.is_duplicate = True
            entry.save()
        else:
            seen[key] = entry.id


def run_reconciliation():
    """
    Main reconciliation engine.
    Matches bank transactions to internal ledger entries.
    Rules:
      - Amount must match exactly
      - Date difference ≤ 2 days
      - Fuzzy match score on narration/description ≥ 60
    """
    # Clear previous results
    ReconciliationResult.objects.all().delete()
    NormalizedLedger.objects.all().delete()

    # Detect duplicates first
    detect_duplicates()

    bank_txns = list(BankTransaction.objects.filter(is_duplicate=False))
    internal_entries = list(InternalLedgerEntry.objects.filter(is_duplicate=False))

    matched_bank_ids = set()
    matched_internal_ids = set()

    # ── Try to match each bank transaction ──
    for bank_tx in bank_txns:
        best_match = None
        best_score = 0

        candidates = [
            e for e in internal_entries
            if e.id not in matched_internal_ids
            and abs(bank_tx.amount - e.amount) < Decimal('0.01')
            and abs((bank_tx.date - e.date).days) <= 2
        ]

        for entry in candidates:
            score = fuzz.token_set_ratio(
                bank_tx.narration.lower(),
                entry.description.lower()
            )
            if score > best_score:
                best_score = score
                best_match = entry

        if best_match and best_score >= 60:
            # ✅ Matched
            matched_bank_ids.add(bank_tx.id)
            matched_internal_ids.add(best_match.id)

            category = best_match.category or auto_categorize(bank_tx.narration)

            ReconciliationResult.objects.create(
                bank_transaction=bank_tx,
                internal_entry=best_match,
                is_matched=True,
                match_score=best_score,
                date_diff=abs((bank_tx.date - best_match.date).days),
                notes=f"Fuzzy score: {best_score}%"
            )

            NormalizedLedger.objects.create(
                date=bank_tx.date,
                amount=bank_tx.amount,
                category=category,
                source='bank',
                reconciliation_status='matched',
                description=bank_tx.narration,
                transaction_type=bank_tx.type,
                bank_transaction=bank_tx,
                internal_entry=best_match,
            )

    # ── Unmatched Bank Transactions ──
    for bank_tx in bank_txns:
        if bank_tx.id not in matched_bank_ids:
            category = auto_categorize(bank_tx.narration)
            ReconciliationResult.objects.create(
                bank_transaction=bank_tx,
                internal_entry=None,
                is_matched=False,
                match_score=0,
                notes="No matching internal entry found"
            )
            NormalizedLedger.objects.create(
                date=bank_tx.date,
                amount=bank_tx.amount,
                category=category,
                source='bank',
                reconciliation_status='unmatched_bank',
                description=bank_tx.narration,
                transaction_type=bank_tx.type,
                bank_transaction=bank_tx,
            )

    # ── Unmatched Internal Entries ──
    for entry in internal_entries:
        if entry.id not in matched_internal_ids:
            ReconciliationResult.objects.create(
                bank_transaction=None,
                internal_entry=entry,
                is_matched=False,
                match_score=0,
                notes="No matching bank transaction found"
            )
            NormalizedLedger.objects.create(
                date=entry.date,
                amount=entry.amount,
                category=entry.category,
                source='internal',
                reconciliation_status='unmatched_internal',
                description=entry.description,
                transaction_type='debit' if entry.category != 'Income' else 'credit',
                internal_entry=entry,
            )

    total = len(bank_txns)
    matched = len(matched_bank_ids)
    return {
        'total_bank': total,
        'total_internal': len(internal_entries),
        'matched': matched,
        'unmatched_bank': total - matched,
        'unmatched_internal': len(internal_entries) - len(matched_internal_ids),
    }
