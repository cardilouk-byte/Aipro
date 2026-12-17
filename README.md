# GAYB AI

Intelligence artificielle personnelle multimodale — assistant autonome local-first.

> **GAYB AI — Une intelligence artificielle. Un visage. Une voix. Une mémoire. Un véritable compagnon numérique.**

## État du projet

Le développement suit les phases définies dans le cahier des charges (voir `docs/PHASES.md`) :

| Phase | Contenu | État |
|-------|---------|------|
| 1 | Fondations : architecture, interface principale, configuration, journalisation | en cours |
| 2 | Intelligence : GAYB CORE, multi-modèles (Ollama local + cloud), mémoire persistante | en cours |
| 3 | Avatar robotique 3D : rendu, animation faciale, visèmes, suivi du regard, états | en cours |
| 4–9 | Voix, vision, outils/expertise, Internet, mobile, tests & distribution | planifiées |

## Structure (Partie 12.2 du cahier des charges)

```
GAYB_AI/
├── apps/desktop/     Application Windows (Tauri 2 + React + TypeScript + Rust)
├── core/             GAYB CORE ENGINE (Python + FastAPI) : intelligence, mémoire, orchestration
├── avatar/           Spécifications du module avatar (implémentation : apps/desktop/src/avatar)
├── vision/ audio/    Modules des phases 5 et 4 (documentés, implémentation à venir)
├── models/           Configuration des modèles locaux et cloud
├── tools/ expertise/ Modules des phases 6–7 (documentés, implémentation à venir)
├── security/ storage/ Conventions de sécurité et de stockage
├── docs/             Documentation technique et d'installation
└── tests/            Tests d'intégration transverses
```

## Démarrage rapide (développement)

```bash
# 1. GAYB CORE (backend local, port 8741)
cd core
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn gayb.main:app --host 127.0.0.1 --port 8741

# 2. Interface (Tauri 2 / Vite)
cd apps/desktop
npm install
npm run dev          # mode navigateur (sans Tauri)
npm run tauri dev    # mode application native Windows
```

GAYB CORE fonctionne sans Internet s'il détecte un modèle local (Ollama). L'assistant de
diagnostic (`GET /diagnostics`) indique précisément ce qui manque et comment le corriger.

## Licences et limites

- Le projet ne reproduit aucun élément graphique ou personnage protégé (JARVIS / Iron Man).
- Les capacités non encore implémentées ne sont jamais simulées : voir `docs/PHASES.md`.
