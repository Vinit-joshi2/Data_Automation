"""
DRF Serializers for Finance App
"""
from rest_framework import serializers
from .models import BankTransaction, InternalLedgerEntry, NormalizedLedger, ReconciliationResult


class BankTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankTransaction
        fields = '__all__'


class InternalLedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = InternalLedgerEntry
        fields = '__all__'


class NormalizedLedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = NormalizedLedger
        fields = '__all__'


class ReconciliationResultSerializer(serializers.ModelSerializer):
    bank_narration = serializers.SerializerMethodField()
    bank_date = serializers.SerializerMethodField()
    internal_description = serializers.SerializerMethodField()
    internal_date = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()

    class Meta:
        model = ReconciliationResult
        fields = [
            'id', 'is_matched', 'match_score', 'date_diff', 'notes',
            'bank_narration', 'bank_date', 'internal_description', 'internal_date', 'amount',
            'reconciled_at'
        ]

    def get_bank_narration(self, obj):
        return obj.bank_transaction.narration if obj.bank_transaction else None

    def get_bank_date(self, obj):
        return obj.bank_transaction.date if obj.bank_transaction else None

    def get_internal_description(self, obj):
        return obj.internal_entry.description if obj.internal_entry else None

    def get_internal_date(self, obj):
        return obj.internal_entry.date if obj.internal_entry else None

    def get_amount(self, obj):
        if obj.bank_transaction:
            return float(obj.bank_transaction.amount)
        if obj.internal_entry:
            return float(obj.internal_entry.amount)
        return None
