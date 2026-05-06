

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='BankTransaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('narration', models.CharField(max_length=500)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('type', models.CharField(choices=[('credit', 'Credit'), ('debit', 'Debit')], max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('is_duplicate', models.BooleanField(default=False)),
            ],
            options={
                'ordering': ['-date'],
                'indexes': [models.Index(fields=['date', 'amount'], name='finance_app_date_2717d3_idx')],
            },
        ),
        migrations.CreateModel(
            name='InternalLedgerEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('description', models.CharField(max_length=500)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('category', models.CharField(max_length=100)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('is_duplicate', models.BooleanField(default=False)),
            ],
            options={
                'ordering': ['-date'],
                'indexes': [models.Index(fields=['date', 'amount'], name='finance_app_date_90c49d_idx')],
            },
        ),
        migrations.CreateModel(
            name='NormalizedLedger',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('category', models.CharField(blank=True, max_length=100)),
                ('source', models.CharField(choices=[('bank', 'Bank'), ('internal', 'Internal')], max_length=10)),
                ('reconciliation_status', models.CharField(choices=[('matched', 'Matched'), ('unmatched_bank', 'Unmatched (Bank)'), ('unmatched_internal', 'Unmatched (Internal)')], default='unmatched_bank', max_length=20)),
                ('description', models.CharField(blank=True, max_length=500)),
                ('transaction_type', models.CharField(blank=True, max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('bank_transaction', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='finance_app.banktransaction')),
                ('internal_entry', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='finance_app.internalledgerentry')),
            ],
            options={
                'ordering': ['-date'],
            },
        ),
        migrations.CreateModel(
            name='ReconciliationResult',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('is_matched', models.BooleanField(default=False)),
                ('match_score', models.FloatField(default=0.0)),
                ('date_diff', models.IntegerField(default=0)),
                ('reconciled_at', models.DateTimeField(auto_now_add=True)),
                ('notes', models.TextField(blank=True)),
                ('bank_transaction', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reconciliations', to='finance_app.banktransaction')),
                ('internal_entry', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reconciliations', to='finance_app.internalledgerentry')),
            ],
            options={
                'ordering': ['-reconciled_at'],
            },
        ),
    ]
