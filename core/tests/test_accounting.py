"""Tests du module comptabilité (Partie 8.2 : calculs exacts et vérifiables)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from gayb.expertise.accounting import (
    AccountingError,
    ExchangeRates,
    JournalEntry,
    JournalLine,
    Ledger,
)


def make_ledger() -> Ledger:
    return Ledger(rates=ExchangeRates({"USD": "135", "EUR": "147"}))


def sample_entry(ledger: Ledger, amount="5000", currency="HTG") -> JournalEntry:
    return JournalEntry.create(
        "2025-03-01",
        "FCT-001",
        currency,
        "Vente au comptant",
        [
            {"account": "571", "label": "Caisse", "debit": amount},
            {"account": "701", "label": "Ventes", "credit": amount},
        ],
    )


def test_balanced_entry_is_posted():
    ledger = make_ledger()
    ledger.post(sample_entry(ledger))
    assert len(ledger.entries) == 1
    assert ledger.entries[0].total() == Decimal(5000)


def test_unbalanced_entry_is_rejected_with_gap():
    with pytest.raises(AccountingError) as excinfo:
        JournalEntry.create(
            "2025-03-01",
            "FCT-002",
            "HTG",
            "erreur volontaire",
            [
                {"account": "571", "debit": "5000"},
                {"account": "701", "credit": "4900"},
            ],
        )
    assert "100" in str(excinfo.value)


def test_debit_and_credit_simultaneous_rejected():
    with pytest.raises(AccountingError):
        JournalLine(account="571", label="x", debit="100", credit="100")


def test_trial_balance_balances_multi_currency():
    ledger = make_ledger()
    ledger.post(sample_entry(ledger, "5000", "HTG"))
    ledger.post(sample_entry(ledger, "100", "USD"))   # 13 500 HTG
    ledger.post(sample_entry(ledger, "50", "EUR"))    # 7 350 HTG
    balance = ledger.trial_balance()
    assert balance["balanced"] is True
    assert Decimal(balance["total_debit_htg"]) == Decimal("25850.00")
    assert "USD=135" in balance["rates_note"]


def test_income_statement_formula():
    ledger = make_ledger()
    ledger.post(sample_entry(ledger, "8000"))
    ledger.post(
        JournalEntry.create(
            "2025-03-02",
            "ACH-001",
            "HTG",
            "Achat marchandises",
            [
                {"account": "601", "debit": "3000"},
                {"account": "571", "credit": "3000"},
            ],
        )
    )
    result = ledger.income_statement()
    assert Decimal(result["produits_htg"]) == Decimal("8000.00")
    assert Decimal(result["charges_htg"]) == Decimal("3000.00")
    assert Decimal(result["resultat_htg"]) == Decimal("5000.00")
    assert result["resultat_label"] == "bénéfice"


def test_general_ledger_running_balance():
    ledger = make_ledger()
    ledger.post(sample_entry(ledger, "5000"))
    ledger.post(
        JournalEntry.create(
            "2025-03-02",
            "ACH-001",
            "HTG",
            "Retrait caisse",
            [
                {"account": "601", "debit": "2000"},
                {"account": "571", "credit": "2000"},
            ],
        )
    )
    account_ledger = ledger.general_ledger("571")
    balances = [Decimal(row["balance_htg"]) for row in account_ledger["rows"]]
    assert balances == [Decimal("5000.00"), Decimal("3000.00")]


def test_balance_sheet_equilibrium():
    ledger = make_ledger()
    ledger.post(
        JournalEntry.create(
            "2025-01-01",
            "CAP-001",
            "HTG",
            "Apport en capital",
            [
                {"account": "521", "debit": "50000"},
                {"account": "101", "credit": "50000"},
            ],
        )
    )
    ledger.post(sample_entry(ledger, "8000"))
    sheet = ledger.balance_sheet()
    assert sheet["equilibre"] is True


def test_unknown_account_rejected():
    ledger = make_ledger()
    with pytest.raises(AccountingError, match="inconnu"):
        ledger.post(
            JournalEntry.create(
                "2025-03-01",
                "X",
                "HTG",
                "n",
                [
                    {"account": "999", "debit": "10"},
                    {"account": "571", "credit": "10"},
                ],
            )
        )


def test_currency_whitelist():
    with pytest.raises(AccountingError, match="Devise"):
        JournalEntry.create(
            "2025-03-01", "X", "GBP", "n",
            [{"account": "571", "debit": "10"}, {"account": "701", "credit": "10"}],
        )


def test_rate_update_affects_conversions():
    rates = ExchangeRates()
    rates.set_rate("USD", "138.5")
    assert rates.to_htg(Decimal(10), "USD") == Decimal("1385.00")
    assert rates.to(Decimal("138.50"), "HTG", "USD") == Decimal("1.00")
