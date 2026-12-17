/** Comptabilité (phase 6) : saisie en partie double, balance, résultats (HTG/USD/EUR). */

import { useCallback, useEffect, useState } from "react";
import {
  getBalanceSheet,
  getIncomeStatement,
  getTrialBalance,
  postJournalEntry,
  setAccountingRate,
  type JournalEntryPayload,
} from "../api/client";

interface TrialBalance {
  rows: { account: string; name: string; debit_htg: string; credit_htg: string; balance_htg: string }[];
  total_debit_htg: string;
  total_credit_htg: string;
  balanced: boolean;
  rates_note: string;
}

const ACCOUNT_OPTIONS = [
  { number: "101", name: "Capital social" },
  { number: "164", name: "Emprunts" },
  { number: "241", name: "Matériel" },
  { number: "310", name: "Stocks" },
  { number: "401", name: "Fournisseurs" },
  { number: "411", name: "Clients" },
  { number: "521", name: "Banques" },
  { number: "571", name: "Caisse" },
  { number: "601", name: "Achats de marchandises" },
  { number: "641", name: "Salaires" },
  { number: "622", name: "Locations" },
  { number: "701", name: "Ventes de marchandises" },
  { number: "711", name: "Prestations de services" },
];

export function AccountingPage() {
  const [balance, setBalance] = useState<TrialBalance | null>(null);
  const [income, setIncome] = useState<{ charges_htg: string; produits_htg: string; resultat_htg: string; resultat_label: string; formula: string } | null>(null);
  const [sheet, setSheet] = useState<{ actif_htg: string; passif_htg: string; equilibre: boolean; formula: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [lines, setLines] = useState([
    { account: "571", label: "", debit: "", credit: "" },
    { account: "701", label: "", debit: "", credit: "" },
  ]);
  const [entry, setEntry] = useState<JournalEntryPayload>({
    date: new Date().toISOString().slice(0, 10),
    reference: "",
    currency: "HTG",
    narrative: "",
    lines: [],
  });

  const refresh = useCallback(async () => {
    try {
      setBalance(await getTrialBalance());
      setIncome(await getIncomeStatement());
      setSheet(await getBalanceSheet());
    } catch (exc) {
      setError(String(exc));
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const updateLine = (index: number, key: string, value: string) => {
    setLines((prev) => prev.map((line, i) => (i === index ? { ...line, [key]: value } : line)));
  };

  const submit = async () => {
    setError(null);
    setNotice(null);
    try {
      const payload: JournalEntryPayload = {
        ...entry,
        lines: lines.map((line) => ({
          account: line.account,
          label: line.label,
          debit: line.debit === "" ? undefined : line.debit,
          credit: line.credit === "" ? undefined : line.credit,
        })),
      };
      const result = await postJournalEntry(payload);
      setNotice(`Écriture ${payload.reference} enregistrée : ${result.total_htg} HTG (partie double validée).`);
      setLines([
        { account: "571", label: "", debit: "", credit: "" },
        { account: "701", label: "", debit: "", credit: "" },
      ]);
      setEntry({ ...entry, reference: "", narrative: "" });
      await refresh();
    } catch (exc) {
      const message = String(exc);
      try {
        const parsed = JSON.parse(message.replace(/^.*?(\{.*\})$/, "$1"));
        setError(parsed.detail ?? message);
      } catch {
        setError(message);
      }
    }
  };

  const updateRate = async () => {
    const code = prompt("Devise (USD ou EUR) :");
    if (!code) return;
    const value = prompt(`Taux : 1 ${code.toUpperCase()} = ? HTG :`);
    if (!value) return;
    try {
      await setAccountingRate(code.toUpperCase(), value);
      await refresh();
      setNotice("Taux mis à jour.");
    } catch (exc) {
      setError(String(exc));
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Nouvelle écriture (partie double)</h2>
        <div className="row-gap">
          <input type="date" value={entry.date} onChange={(e) => setEntry({ ...entry, date: e.target.value })} />
          <input
            value={entry.reference}
            onChange={(e) => setEntry({ ...entry, reference: e.target.value })}
            placeholder="Référence (ex. : FCT-001)"
          />
          <select value={entry.currency} onChange={(e) => setEntry({ ...entry, currency: e.target.value })}>
            <option value="HTG">HTG (gourde)</option>
            <option value="USD">USD</option>
            <option value="EUR">EUR</option>
          </select>
          <input
            value={entry.narrative}
            onChange={(e) => setEntry({ ...entry, narrative: e.target.value })}
            placeholder="Libellé"
            style={{ flex: 1 }}
          />
        </div>
        {lines.map((line, index) => (
          <div className="row-gap" key={index}>
            <select value={line.account} onChange={(e) => updateLine(index, "account", e.target.value)}>
              {ACCOUNT_OPTIONS.map((option) => (
                <option key={option.number} value={option.number}>
                  {option.number} — {option.name}
                </option>
              ))}
            </select>
            <input
              value={line.label}
              onChange={(e) => updateLine(index, "label", e.target.value)}
              placeholder="Libellé de ligne"
            />
            <input
              value={line.debit}
              onChange={(e) => updateLine(index, "debit", e.target.value)}
              placeholder="Débit"
              inputMode="decimal"
              style={{ width: 110 }}
            />
            <input
              value={line.credit}
              onChange={(e) => updateLine(index, "credit", e.target.value)}
              placeholder="Crédit"
              inputMode="decimal"
              style={{ width: 110 }}
            />
          </div>
        ))}
        <div className="row-gap">
          <button
            type="button"
            className="btn"
            onClick={() => setLines((prev) => [...prev, { account: "571", label: "", debit: "", credit: "" }])}
          >
            + Ligne
          </button>
          <button type="button" className="btn primary" onClick={() => void submit()}>
            Enregistrer l'écriture
          </button>
          <button type="button" className="btn" onClick={() => void updateRate()}>
            Taux de change
          </button>
        </div>
        {notice && <p className="check-ok">{notice}</p>}
        {error && <p className="chat-error">{error}</p>}
      </div>

      {balance && (
        <div className="panel">
          <h2>Balance générale (HTG) {balance.balanced ? "✓ équilibrée" : "✗ déséquilibrée"}</h2>
          <table className="audit-table">
            <thead>
              <tr><th>Compte</th><th>Intitulé</th><th>Débit</th><th>Crédit</th><th>Solde</th></tr>
            </thead>
            <tbody>
              {balance.rows.map((row) => (
                <tr key={row.account}>
                  <td>{row.account}</td><td>{row.name}</td>
                  <td>{row.debit_htg}</td><td>{row.credit_htg}</td><td>{row.balance_htg}</td>
                </tr>
              ))}
              <tr>
                <td colSpan={2}><strong>Totaux</strong></td>
                <td><strong>{balance.total_debit_htg}</strong></td>
                <td><strong>{balance.total_credit_htg}</strong></td>
                <td />
              </tr>
            </tbody>
          </table>
          <p className="muted">{balance.rates_note}</p>
        </div>
      )}

      {income && sheet && (
        <div className="panel">
          <h2>États financiers (HTG)</h2>
          <div className="stat-row">
            <div className="stat">
              <span className="muted">Produits</span>
              <strong>{income.produits_htg}</strong>
            </div>
            <div className="stat">
              <span className="muted">Charges</span>
              <strong>{income.charges_htg}</strong>
            </div>
            <div className="stat">
              <span className="muted">Résultat ({income.formula})</span>
              <strong>{income.resultat_htg} — {income.resultat_label}</strong>
            </div>
          </div>
          <div className="stat-row">
            <div className="stat">
              <span className="muted">Actif</span>
              <strong>{sheet.actif_htg}</strong>
            </div>
            <div className="stat">
              <span className="muted">Passif + résultat</span>
              <strong>{sheet.passif_htg}</strong>
            </div>
            <div className="stat">
              <span className="muted">{sheet.formula}</span>
              <strong>{sheet.equilibre ? "✓ équilibré" : "✗ déséquilibre"}</strong>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
