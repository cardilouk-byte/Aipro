"""Module comptabilité (Partie 8.2) : journal, grand livre, balance, états.

Calculs exacts et vérifiables : chaque écriture est validée en partie double
(somme des débits = somme des crédits), les devises sont converties avec des
taux explicites, et chaque résultat expose ses formules.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import ClassVar

SUPPORTED_CURRENCIES = ("HTG", "USD", "EUR")


class AccountingError(Exception):
    """Erreur métier comptable (écriture déséquilibrée, compte inconnu…)."""


@dataclass(frozen=True)
class Currency:
    code: str

    def __post_init__(self) -> None:
        if self.code not in SUPPORTED_CURRENCIES:
            raise AccountingError(
                f"Devise non prise en charge : {self.code}. Autorisées : {', '.join(SUPPORTED_CURRENCIES)}"
            )


class ExchangeRates:
    """Taux explicites, base HTG : 1 unité de devise X = taux[X] HTG.

    Les taux par défaut sont des placeholders de configuration : ils doivent
    être ajustés par l'utilisateur (set_rate) avant tout traitement réel —
    cette limite est signalée dans chaque rapport.
    """

    DEFAULTS: ClassVar[dict[str, Decimal]] = {"HTG": Decimal(1), "USD": Decimal(132), "EUR": Decimal(145)}

    def __init__(self, rates: dict[str, str | Decimal] | None = None):
        provided = rates or {}
        self.rates: dict[str, Decimal] = {
            code: Decimal(str(provided.get(code, default))) for code, default in self.DEFAULTS.items()
        }

    def set_rate(self, code: str, htg_per_unit: str | Decimal) -> None:
        Currency(code)
        value = Decimal(str(htg_per_unit))
        if value <= 0:
            raise AccountingError("Un taux de change doit être strictement positif.")
        self.rates[code] = value

    def to_htg(self, amount: Decimal, code: str) -> Decimal:
        Currency(code)
        return (amount * self.rates[code]).quantize(Decimal("0.01"), ROUND_HALF_UP)

    def to(self, amount: Decimal, from_code: str, to_code: str) -> Decimal:
        htg = self.to_htg(amount, from_code)
        Currency(to_code)
        return (htg / self.rates[to_code]).quantize(Decimal("0.01"), ROUND_HALF_UP)


DEFAULT_CHART: dict[str, tuple[str, str]] = {
    # Numérotation inspirée de SYSCOHADA (Haïti) — extensible par l'utilisateur.
    "101": ("Capital social", "capitaux"),
    "164": ("Emprunts", "capitaux"),
    "241": ("Matériel", "actif_immobilise"),
    "281": ("Amortissements", "actif_immobilise"),
    "310": ("Stocks", "actif_circulant"),
    "411": ("Clients", "actif_circulant"),
    "401": ("Fournisseurs", "passif_circulant"),
    "521": ("Banques", "tresorerie"),
    "571": ("Caisse", "tresorerie"),
    "601": ("Achats de marchandises", "charge"),
    "641": ("Salaires", "charge"),
    "622": ("Locations", "charge"),
    "701": ("Ventes de marchandises", "produit"),
    "711": ("Prestations de services", "produit"),
}

BALANCE_SHEET_CLASSES = {"capitaux", "actif_immobilise", "actif_circulant", "passif_circulant", "tresorerie"}
INCOME_CLASSES = {"charge", "produit"}


@dataclass
class JournalLine:
    account: str
    label: str
    debit: Decimal = Decimal(0)
    credit: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        self.debit = Decimal(str(self.debit))
        self.credit = Decimal(str(self.credit))
        if self.debit < 0 or self.credit < 0:
            raise AccountingError("Les montants ne peuvent pas être négatifs : inversez débit/crédit.")
        if self.debit > 0 and self.credit > 0:
            raise AccountingError(f"Ligne {self.account} : débit et crédit simultanés interdits.")
        if self.debit == 0 and self.credit == 0:
            raise AccountingError(f"Ligne {self.account} : montant nul interdit.")


@dataclass
class JournalEntry:
    date: str
    reference: str
    currency: str
    narrative: str
    lines: list[JournalLine]
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    @classmethod
    def create(
        cls,
        entry_date: str,
        reference: str,
        currency: str,
        narrative: str,
        lines: Iterable[dict | JournalLine],
    ) -> JournalEntry:
        parsed: list[JournalLine] = []
        for line in lines:
            if isinstance(line, JournalLine):
                parsed.append(line)
            else:
                parsed.append(
                    JournalLine(
                        account=str(line["account"]),
                        label=str(line.get("label", "")),
                        debit=line.get("debit", 0),
                        credit=line.get("credit", 0),
                    )
                )
        if len(parsed) < 2:
            raise AccountingError("Une écriture comptable comporte au moins deux lignes.")
        total_debit = sum((line.debit for line in parsed), Decimal(0))
        total_credit = sum((line.credit for line in parsed), Decimal(0))
        if total_debit != total_credit:
            raise AccountingError(
                f"Écriture déséquilibrée : débits {total_debit} ≠ crédits {total_credit} "
                f"(écart {total_debit - total_credit})."
            )
        Currency(currency)
        try:
            date.fromisoformat(entry_date)
        except ValueError as exc:
            raise AccountingError(f"Date invalide : {entry_date}") from exc
        return cls(
            date=entry_date,
            reference=reference,
            currency=currency,
            narrative=narrative,
            lines=parsed,
        )

    def total(self) -> Decimal:
        return sum((line.debit for line in self.lines), Decimal(0))


class Ledger:
    """Journal + grand livre + balance, **persistés en SQLite**.

    Chaque écriture, compte ajouté et taux de change survit au redémarrage de
    GAYB CORE : la comptabilité fait partie de la mémoire persistante.
    """

    def __init__(
        self,
        db=None,
        chart: dict[str, tuple[str, str]] | None = None,
        rates: ExchangeRates | None = None,
    ):
        self.db = db
        self.chart = dict(chart or DEFAULT_CHART)
        self.rates = rates or ExchangeRates()
        self.entries: list[JournalEntry] = []
        if db is not None:
            self._load_chart()
            self._load_rates()
            self._load_entries()

    # ---- Persistance ----

    def _load_chart(self) -> None:
        assert self.db is not None
        for row in self.db.query("SELECT * FROM accounting_chart"):
            self.chart[row["number"]] = (row["name"], row["category"])

    def _load_rates(self) -> None:
        assert self.db is not None
        for row in self.db.query("SELECT * FROM accounting_rates"):
            self.rates.rates[row["code"]] = Decimal(row["htg_per_unit"])

    def _load_entries(self) -> None:
        assert self.db is not None
        self.entries = []
        for row in self.db.query("SELECT * FROM journal_entries ORDER BY created_at, id"):
            lines = [
                JournalLine(
                    account=line["account"],
                    label=line["label"],
                    debit=Decimal(line["debit"]),
                    credit=Decimal(line["credit"]),
                )
                for line in self.db.query(
                    "SELECT * FROM journal_lines WHERE entry_id = ?", (row["id"],)
                )
            ]
            self.entries.append(
                JournalEntry(
                    date=row["entry_date"],
                    reference=row["reference"],
                    currency=row["currency"],
                    narrative=row["narrative"],
                    lines=lines,
                    created_at=row["created_at"],
                )
            )

    def _persist_entry(self, entry: JournalEntry) -> None:
        assert self.db is not None
        entry_id = uuid.uuid4().hex
        self.db.execute(
            "INSERT INTO journal_entries (id, entry_date, reference, currency, narrative, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (entry_id, entry.date, entry.reference, entry.currency, entry.narrative, entry.created_at),
        )
        for line in entry.lines:
            self.db.execute(
                "INSERT INTO journal_lines (id, entry_id, account, label, debit, credit)"
                " VALUES (?,?,?,?,?,?)",
                (
                    uuid.uuid4().hex,
                    entry_id,
                    line.account,
                    line.label,
                    str(line.debit),
                    str(line.credit),
                ),
            )

    def add_account(self, number: str, name: str, category: str) -> None:
        if category not in BALANCE_SHEET_CLASSES | INCOME_CLASSES:
            raise AccountingError(
                f"Catégorie inconnue : {category}. Autorisées : "
                f"{', '.join(sorted(BALANCE_SHEET_CLASSES | INCOME_CLASSES))}"
            )
        self.chart[number] = (name, category)
        if self.db is not None:
            self.db.execute(
                "INSERT INTO accounting_chart (number, name, category) VALUES (?,?,?)"
                " ON CONFLICT(number) DO UPDATE SET name = excluded.name, category = excluded.category",
                (number, name, category),
            )

    def set_rate(self, code: str, htg_per_unit: str | Decimal) -> None:
        self.rates.set_rate(code, htg_per_unit)
        if self.db is not None:
            self.db.execute(
                "INSERT INTO accounting_rates (code, htg_per_unit) VALUES (?,?)"
                " ON CONFLICT(code) DO UPDATE SET htg_per_unit = excluded.htg_per_unit",
                (code, str(self.rates.rates[code])),
            )

    def post(self, entry: JournalEntry) -> JournalEntry:
        for line in entry.lines:
            if line.account not in self.chart:
                raise AccountingError(
                    f"Compte {line.account} inconnu du plan comptable. Ajoutez-le d'abord (add_account)."
                )
        self.entries.append(entry)
        if self.db is not None:
            self._persist_entry(entry)
        return entry

    def general_ledger(self, account: str) -> dict:
        """Grand livre d'un compte : lignes datées + solde progressif."""
        if account not in self.chart:
            raise AccountingError(f"Compte {account} inconnu du plan comptable.")
        _, category = self.chart[account]
        debit_natural = category in {"actif_immobilise", "actif_circulant", "tresorerie", "charge"}
        rows: list[dict] = []
        balance = Decimal(0)
        for entry in self.entries:
            for line in entry.lines:
                if line.account != account:
                    continue
                htg_amount = self.rates.to_htg(line.debit - line.credit, entry.currency)
                balance += htg_amount if debit_natural else -htg_amount
                rows.append(
                    {
                        "date": entry.date,
                        "reference": entry.reference,
                        "label": line.label or entry.narrative,
                        "debit_htg": str(self.rates.to_htg(line.debit, entry.currency)),
                        "credit_htg": str(self.rates.to_htg(line.credit, entry.currency)),
                        "balance_htg": str(balance),
                    }
                )
        return {
            "account": account,
            "name": self.chart[account][0],
            "category": category,
            "rows": rows,
            "closing_balance_htg": str(balance),
        }

    def trial_balance(self) -> dict:
        """Balance générale : totaux débit/crédit par compte, en HTG."""
        totals: dict[str, dict[str, Decimal]] = {}
        for account in self.chart:
            totals[account] = {"debit": Decimal(0), "credit": Decimal(0)}
        for entry in self.entries:
            for line in entry.lines:
                totals[line.account]["debit"] += self.rates.to_htg(line.debit, entry.currency)
                totals[line.account]["credit"] += self.rates.to_htg(line.credit, entry.currency)
        rows = [
            {
                "account": account,
                "name": self.chart[account][0],
                "category": self.chart[account][1],
                "debit_htg": str(values["debit"]),
                "credit_htg": str(values["credit"]),
                "balance_htg": str(values["debit"] - values["credit"]),
            }
            for account, values in totals.items()
            if values["debit"] or values["credit"]
        ]
        total_debit = sum((Decimal(row["debit_htg"]) for row in rows), Decimal(0))
        total_credit = sum((Decimal(row["credit_htg"]) for row in rows), Decimal(0))
        return {
            "rows": rows,
            "total_debit_htg": str(total_debit),
            "total_credit_htg": str(total_credit),
            "balanced": total_debit == total_credit,
            "rates_note": "Taux de change actifs : "
            + ", ".join(f"{code}={rate}" for code, rate in self.rates.rates.items())
            + ". Ajustez-les avant tout usage réel (set_rate).",
        }

    def income_statement(self) -> dict:
        """Compte de résultat : produits − charges (en HTG)."""
        charges = Decimal(0)
        produits = Decimal(0)
        details: dict[str, dict[str, Decimal]] = {}
        for entry in self.entries:
            for line in entry.lines:
                category = self.chart[line.account][1]
                if category not in INCOME_CLASSES:
                    continue
                htg = self.rates.to_htg(line.debit - line.credit, entry.currency)
                bucket = details.setdefault(
                    line.account,
                    {"name": self.chart[line.account][0], "net_htg": Decimal(0)},
                )
                bucket["net_htg"] += -htg if category == "produit" else htg
                if category == "charge":
                    charges += htg
                else:
                    produits += -htg
        result = produits - charges
        return {
            "charges_htg": str(charges),
            "produits_htg": str(produits),
            "resultat_htg": str(result),
            "resultat_label": "bénéfice" if result >= 0 else "perte",
            "formula": "résultat = produits − charges",
            "details": {account: {**values, "net_htg": str(values["net_htg"])} for account, values in details.items()},
        }

    def balance_sheet(self) -> dict:
        """Bilan simplifié : actif / passif à partir des soldes de comptes."""
        actif = Decimal(0)
        passif = Decimal(0)
        sections: dict[str, Decimal] = {}
        for account, (_, category) in self.chart.items():
            if category not in BALANCE_SHEET_CLASSES:
                continue
            ledger = self.general_ledger(account)
            balance = Decimal(ledger["closing_balance_htg"])
            sections[account] = balance
            if category in {"actif_immobilise", "actif_circulant", "tresorerie"}:
                actif += balance
            else:
                passif += balance
        resultat = Decimal(self.income_statement()["resultat_htg"])
        return {
            "actif_htg": str(actif),
            "passif_htg": str(passif + resultat),
            "resultat_reporte_htg": str(resultat),
            "equilibre": actif == passif + resultat,
            "formula": "actif = passif + résultat (capitaux propres)",
            "sections": {account: str(balance) for account, balance in sections.items()},
            "rates_note": "Soldes exprimés en HTG via les taux actifs (voir balance).",
        }

    def export(self) -> dict:
        return {
            "chart": {number: list(info) for number, info in self.chart.items()},
            "rates": {code: str(rate) for code, rate in self.rates.rates.items()},
            "entries": [
                {
                    "date": entry.date,
                    "reference": entry.reference,
                    "currency": entry.currency,
                    "narrative": entry.narrative,
                    "total_htg": str(self.rates.to_htg(entry.total(), entry.currency)),
                    "lines": [
                        {"account": line.account, "label": line.label, "debit": str(line.debit), "credit": str(line.credit)}
                        for line in entry.lines
                    ],
                }
                for entry in self.entries
            ],
        }


def parse_amount(value: object) -> Decimal:
    try:
        return Decimal(str(value))
    except InvalidOperation as exc:
        raise AccountingError(f"Montant invalide : {value!r}") from exc
