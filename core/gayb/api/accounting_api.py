"""API comptabilité : écritures validées, grand livre, balance, états (Partie 8.2)."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from gayb.expertise.accounting import AccountingError, JournalEntry, Ledger
from gayb.runtime import get_runtime

router = APIRouter(prefix="/accounting", tags=["accounting"])

_ledger: Ledger | None = None


def get_ledger() -> Ledger:
    global _ledger
    if _ledger is None:
        _ledger = Ledger(db=get_runtime().db)
    return _ledger


class JournalLineIn(BaseModel):
    account: str
    label: str = ""
    debit: Decimal = Decimal(0)
    credit: Decimal = Decimal(0)


class JournalEntryIn(BaseModel):
    date: str
    reference: str = Field(min_length=1)
    currency: str = "HTG"
    narrative: str = ""
    lines: list[JournalLineIn]


class AccountIn(BaseModel):
    number: str
    name: str
    category: str


class RateIn(BaseModel):
    code: str
    htg_per_unit: Decimal


@router.post("/entries")
async def post_entry(entry: JournalEntryIn):
    try:
        journal_entry = JournalEntry.create(
            entry.date,
            entry.reference,
            entry.currency,
            entry.narrative,
            [line.model_dump() for line in entry.lines],
        )
        saved = get_ledger().post(journal_entry)
    except AccountingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    get_runtime().audit.log("accounting_entry", f"{entry.reference} ({entry.currency})")
    return {
        "posted": True,
        "reference": saved.reference,
        "total_htg": str(get_ledger().rates.to_htg(saved.total(), saved.currency)),
        "formula": "somme(débits) = somme(crédits) ✓",
    }


@router.get("/journal")
async def journal():
    return get_ledger().export()


@router.get("/ledger/{account}")
async def general_ledger(account: str):
    try:
        return get_ledger().general_ledger(account)
    except AccountingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/trial-balance")
async def trial_balance():
    return get_ledger().trial_balance()


@router.get("/income-statement")
async def income_statement():
    return get_ledger().income_statement()


@router.get("/balance-sheet")
async def balance_sheet():
    return get_ledger().balance_sheet()


@router.post("/accounts")
async def add_account(account: AccountIn):
    try:
        get_ledger().add_account(account.number, account.name, account.category)
        get_runtime().audit.log("accounting_account_add", f"{account.number} {account.name}")
    except AccountingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"ok": True, "chart_size": len(get_ledger().chart)}


@router.post("/rates")
async def set_rate(rate: RateIn):
    try:
        get_ledger().set_rate(rate.code, rate.htg_per_unit)
    except AccountingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    get_runtime().audit.log("accounting_rate", f"{rate.code}={rate.htg_per_unit}")
    return {"ok": True, "rates": {code: str(value) for code, value in get_ledger().rates.rates.items()}}
