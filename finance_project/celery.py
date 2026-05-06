"""
Celery configuration for Finance Automation
Background tasks:
  - Scheduled reconciliation (daily)
  - Periodic duplicate detection
"""
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finance_project.settings')

app = Celery('finance_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
