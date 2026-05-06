"""
Finance App API Views
Endpoints:
  POST /api/upload/bank/         - Upload bank_statement.csv
  POST /api/upload/ledger/       - Upload internal_ledger.csv
  POST /api/reconcile/           - Run reconciliation engine
  GET  /api/summary/             - Total credits, debits, unmatched
  GET  /api/reconciliation/      - Matched / unmatched list
  GET  /api/category-breakdown/  - Expenses by category
  GET  /api/ledger/              - Full normalized ledger
  GET  /api/export/csv/          - Export ledger as CSV
  GET  /dashboard/               - HTML dashboard
"""
import io
import csv
from collections import defaultdict
from decimal import Decimal

import pandas as pd
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import BankTransaction, InternalLedgerEntry, NormalizedLedger, ReconciliationResult
from .serializers import ReconciliationResultSerializer, NormalizedLedgerSerializer
from .reconciliation import run_reconciliation, auto_categorize



# DATA INGESTION

@api_view(['POST'])
def upload_bank_statement(request):
    """Upload bank_statement.csv and store in DB."""
    file = request.FILES.get('file')
    if not file:
        return Response({'error': 'No file provided'}, status=400)

    try:
        df = pd.read_csv(file)
        df.columns = df.columns.str.strip().str.lower()
        required = {'date', 'narration', 'amount', 'type'}
        if not required.issubset(set(df.columns)):
            return Response({'error': f'Missing columns. Required: {required}'}, status=400)

        created, skipped = 0, 0
        for _, row in df.iterrows():
            obj, is_new = BankTransaction.objects.get_or_create(
                date=pd.to_datetime(row['date']).date(),
                narration=str(row['narration']).strip(),
                amount=Decimal(str(row['amount'])),
                type=str(row['type']).strip().lower(),
            )
            if is_new:
                created += 1
            else:
                skipped += 1

        return Response({'message': f'Bank statement uploaded', 'created': created, 'skipped_duplicates': skipped})
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['POST'])
def upload_internal_ledger(request):
    """Upload internal_ledger.csv and store in DB."""
    file = request.FILES.get('file')
    if not file:
        return Response({'error': 'No file provided'}, status=400)

    try:
        df = pd.read_csv(file)
        df.columns = df.columns.str.strip().str.lower()
        required = {'date', 'description', 'amount', 'category'}
        if not required.issubset(set(df.columns)):
            return Response({'error': f'Missing columns. Required: {required}'}, status=400)

        created, skipped = 0, 0
        for _, row in df.iterrows():
            obj, is_new = InternalLedgerEntry.objects.get_or_create(
                date=pd.to_datetime(row['date']).date(),
                description=str(row['description']).strip(),
                amount=Decimal(str(row['amount'])),
                category=str(row['category']).strip(),
            )
            if is_new:
                created += 1
            else:
                skipped += 1

        return Response({'message': 'Internal ledger uploaded', 'created': created, 'skipped_duplicates': skipped})
    except Exception as e:
        return Response({'error': str(e)}, status=500)


# RECONCILIATION

@api_view(['POST'])
def trigger_reconciliation(request):
    """Run the reconciliation engine."""
    try:
        result = run_reconciliation()
        return Response({'message': 'Reconciliation complete', **result})
    except Exception as e:
        return Response({'error': str(e)}, status=500)


# API: /summary

@api_view(['GET'])
def summary(request):
    """
    Returns:
      - total_credits: sum of all credit transactions
      - total_debits: sum of all debit transactions
      - net_balance: credits - debits
      - unmatched_amount: sum of unmatched transactions
      - matched_count / unmatched_count
    """
    bank_txns = BankTransaction.objects.filter(is_duplicate=False)
    total_credits = sum(t.amount for t in bank_txns if t.type == 'credit')
    total_debits = sum(t.amount for t in bank_txns if t.type == 'debit')

    unmatched = NormalizedLedger.objects.exclude(reconciliation_status='matched')
    unmatched_amount = sum(e.amount for e in unmatched)

    matched_count = ReconciliationResult.objects.filter(is_matched=True).count()
    unmatched_count = ReconciliationResult.objects.filter(is_matched=False).count()

    return Response({
        'total_credits': float(total_credits),
        'total_debits': float(total_debits),
        'net_balance': float(total_credits - total_debits),
        'unmatched_amount': float(unmatched_amount),
        'matched_transactions': matched_count,
        'unmatched_transactions': unmatched_count,
        'total_bank_transactions': bank_txns.count(),
        'total_internal_entries': InternalLedgerEntry.objects.filter(is_duplicate=False).count(),
    })



# API: /reconciliation

@api_view(['GET'])
def reconciliation_list(request):
    """
    Returns matched and unmatched transaction pairs.
    Query params: ?status=matched|unmatched
    """
    status_filter = request.query_params.get('status')

    qs = ReconciliationResult.objects.all()
    if status_filter == 'matched':
        qs = qs.filter(is_matched=True)
    elif status_filter == 'unmatched':
        qs = qs.filter(is_matched=False)

    serializer = ReconciliationResultSerializer(qs, many=True)
    matched = [r for r in serializer.data if r['is_matched']]
    unmatched = [r for r in serializer.data if not r['is_matched']]

    return Response({
        'matched': matched,
        'unmatched': unmatched,
        'summary': {
            'matched_count': len(matched),
            'unmatched_count': len(unmatched),
        }
    })



# API: /category-breakdown

@api_view(['GET'])
def category_breakdown(request):
    """
    Returns expenses grouped by category.
    """
    ledger = NormalizedLedger.objects.all()
    breakdown = defaultdict(float)
    for entry in ledger:
        cat = entry.category or 'Miscellaneous'
        breakdown[cat] += float(entry.amount)

    sorted_breakdown = sorted(breakdown.items(), key=lambda x: x[1], reverse=True)

    return Response({
        'categories': [
            {'category': cat, 'total': amount}
            for cat, amount in sorted_breakdown
        ]
    })



# API: /ledger


@api_view(['GET'])
def ledger_list(request):
    """Full normalized ledger with optional filters."""
    qs = NormalizedLedger.objects.all()

    # Filters
    status = request.query_params.get('status')
    source = request.query_params.get('source')
    category = request.query_params.get('category')

    if status:
        qs = qs.filter(reconciliation_status=status)
    if source:
        qs = qs.filter(source=source)
    if category:
        qs = qs.filter(category__icontains=category)

    serializer = NormalizedLedgerSerializer(qs, many=True)
    return Response({'count': qs.count(), 'results': serializer.data})


# EXPORT: CSV


@api_view(['GET'])
def export_csv(request):
    """Export the normalized ledger as a downloadable CSV."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="normalized_ledger.csv"'

    writer = csv.writer(response)
    writer.writerow(['Date', 'Description', 'Amount', 'Category', 'Source', 'Reconciliation Status', 'Transaction Type'])

    for entry in NormalizedLedger.objects.all():
        writer.writerow([
            entry.date, entry.description, entry.amount,
            entry.category, entry.source, entry.reconciliation_status,
            entry.transaction_type
        ])

    return response



# DASHBOARD VIEW


def dashboard(request):
    """Render the HTML dashboard."""
    return render(request, 'finance_app/dashboard.html')
