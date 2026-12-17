"""Tests de la persistance comptable (mémoire persistante, Partie 4)."""

from __future__ import annotations

from decimal import Decimal

from gayb.expertise.accounting import JournalEntry, Ledger
from gayb.memory.database import Database


def sample(ledger: Ledger) -> None:
    ledger.post(
        JournalEntry.create(
            "2025-03-01",
            "FCT-001",
            "HTG",
            "Vente au comptant",
            [
                {"account": "571", "label": "Caisse", "debit": "5000"},
                {"account": "701", "label": "Ventes", "credit": "5000"},
            ],
        )
    )


def test_journal_survives_restart(tmp_path):
    db = Database(tmp_path / "acc.db")
    ledger = Ledger(db=db)
    sample(ledger)
    ledger.add_account("702", "Ventes de produits finis", "produit")
    ledger.set_rate("USD", "139.5")

    reopened = Ledger(db=db)
    assert len(reopened.entries) == 1
    assert reopened.entries[0].reference == "FCT-001"
    assert reopened.entries[0].total() == Decimal(5000)
    assert "702" in reopened.chart
    assert reopened.rates.rates["USD"] == Decimal("139.5")
    assert reopened.trial_balance()["balanced"] is True


def test_persisted_entries_drive_statements(tmp_path):
    db = Database(tmp_path / "acc.db")
    first = Ledger(db=db)
    sample(first)

    second = Ledger(db=db)
    income = second.income_statement()
    assert Decimal(income["produits_htg"]) == Decimal("5000.00")
    assert Decimal(income["resultat_htg"]) == Decimal("5000.00")


def test_memory_only_ledger_still_works():
    ledger = Ledger()
    sample(ledger)
    assert len(ledger.entries) == 1
