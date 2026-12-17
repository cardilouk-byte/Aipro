/** Navigation latérale : uniquement des modules réellement implémentés (Partie 16). */

export interface NavItem {
  key: string;
  label: string;
  hint: string;
}

export const NAV_ITEMS: NavItem[] = [
  { key: "home", label: "Accueil", hint: "Vue d'ensemble et diagnostic" },
  { key: "assistant", label: "Assistant", hint: "Conversation, micro et voix" },
  { key: "conversations", label: "Conversations", hint: "Historique persistant" },
  { key: "memory", label: "Mémoire", hint: "Mémoire structurée et recherche" },
  { key: "vision", label: "Vision", hint: "Caméra et analyse d'images locale" },
  { key: "search", label: "Recherche", hint: "Recherche Internet avec sources" },
  { key: "accounting", label: "Comptabilité", hint: "Écritures, balance, états (HTG/USD/EUR)" },
  { key: "projects", label: "Projets", hint: "Tâches et suivi des travaux" },
  { key: "tools", label: "Outils", hint: "Calculatrice exacte, état des moteurs" },
  { key: "files", label: "Fichiers", hint: "Zone autorisée, permissions" },
  { key: "models", label: "Modèles IA", hint: "Moteurs locaux et cloud" },
  { key: "settings", label: "Paramètres", hint: "Fournisseurs et routage" },
  { key: "security", label: "Sécurité", hint: "Journal d'audit et permissions" },
];

interface SidebarProps {
  active: string;
  onNavigate: (key: string) => void;
}

export function Sidebar({ active, onNavigate }: SidebarProps) {
  return (
    <nav className="sidebar">
      <div className="brand">
        <div className="brand-mark" />
        <div>
          <div className="brand-name">GAYB AI</div>
          <div className="brand-sub">Compagnon IA personnel</div>
        </div>
      </div>
      <ul>
        {NAV_ITEMS.map((item) => (
          <li key={item.key}>
            <button
              type="button"
              className={active === item.key ? "nav-item active" : "nav-item"}
              onClick={() => onNavigate(item.key)}
              title={item.hint}
            >
              {item.label}
            </button>
          </li>
        ))}
      </ul>
      <div className="sidebar-note">
        Phase 8 (mobile) et l'installateur signé sont documentés : voir docs/PHASES.md.
        Aucun module n'est simulé.
      </div>
    </nav>
  );
}
