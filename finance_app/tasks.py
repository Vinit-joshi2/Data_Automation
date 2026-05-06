"""
Celery Background Tasks
- auto_reconcile: runs reconciliation daily
- detect_duplicate_task: detects and flags duplicates
"""
from celery import shared_task
from .reconciliation import run_reconciliation, detect_duplicates


@shared_task
def auto_reconcile():
    """
    Background task: Run reconciliation automatically.
    Can be scheduled via Celery Beat (daily at midnight).
    """
    result = run_reconciliation()
    return f"Reconciliation complete: {result}"


@shared_task
def detect_duplicate_task():
    """
    Background task: Detect and flag duplicate entries.
    """
    detect_duplicates()
    return "Duplicate detection complete"
