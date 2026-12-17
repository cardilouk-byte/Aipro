# GAYB AI

Intelligence artificielle personnelle multimodale — assistant autonome local-first.

[![CI](https://github.com/cardilouk-byte/Aipro/actions/workflows/ci.yml/badge.svg)](https://github.com/cardilouk-byte/Aipro/actions/workflows/ci.yml)

> **GAYB AI — Une intelligence artificielle. Un visage. Une voix. Une mémoire. Un véritable compagnon numérique.**

## État du projet

Le développement suit les phases définies dans le cahier des charges (voir `docs/PHASES.md`) :

| Phase | Contenu | État |
|-------|---------|------|
| 1 | Fondations : architecture, interface principale, configuration, journalisation | ✅ |
| 2 | Intelligence : GAYB CORE, multi-modèles (Ollama local + cloud), mémoire persistante | ✅ |
| 3 | Avatar robotique 3D : rendu, animation faciale, visèmes, suivi du regard, états | ✅ |
| 4 | Voix : STT/TTS locaux, interruption, lipsync piloté par l'audio | ✅ |
| 5 | Vision : caméra + analyse d'images par modèle local | ✅ |
| 6 | Outils & expertises : comptabilité multi-devise, fichiers, calculs, projets | ✅ |
| 7 | Internet : recherche avec sources, intégrée à l'orchestrateur | ✅ |
| 8 | Mobile : squelette Flutter (à compiler avec le SDK Flutter) | ◐ |
| 9 | Distribution : CI, installateur NSIS (à exécuter sur Windows) | ◐ |

Les états détaillés et les tests d'acceptation (Partie 18) sont dans
`docs/PHASES.md` et `docs/TESTS_ACCEPTATION.md`. Aucune capacité n'est simulée.

## Structure (Partie 12.2 du cahier des charges)

```
GAYB_AI/
├── apps/desktop/     Application Windows (Tauri 2 + React + TypeScript + Rust)
├── apps/mobile/      Application Android/iOS (Flutter, à générer/compiler — phase 8)
├── core/             GAYB CORE ENGINE (Python + FastAPI) : intelligence, mémoire, voix, vision
├── avatar/           Spécifications du module avatar (implémentation : apps/desktop/src/avatar)
├── docs/             Architecture, phases, installation, guide utilisateur, tests d'acceptation
├── installers/       Procédure d'installation/distribution (NSIS, signature)
└── .github/          CI : ruff + pytest (core), tsc + vitest + build (interface)
```

## Démarrage rapide (développement)

```bash
# 1. GAYB CORE (backend local, port 8741)
cd core
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e ".[dev,voice]"
uvicorn gayb.main:app --host 127.0.0.1 --port 8741

# 2. Interface (Tauri 2 / Vite)
cd apps/desktop
npm install
npm run dev          # mode navigateur (sans Tauri)
npm run tauri dev    # mode application native Windows
```

GAYB CORE fonctionne sans Internet s'il détecte un modèle local (Ollama). L'assistant de
diagnostic (page Accueil, ou `GET /diagnostics`) indique précisément ce qui manque et comment
le corriger.

## Documentation

- **Utilisateur** : `docs/USER_GUIDE.md`
- **Technique** : `docs/ARCHITECTURE.md`
- **Installation et modèles locaux** : `docs/INSTALLATION.md`
- **Sauvegarde/restauration** : `docs/INSTALLATION.md` §8

## Licences et limites

- Le projet ne reproduit aucun élément graphique ou personnage protégé (JARVIS / Iron Man).
- Les capacités non encore implémentées ne sont jamais simulées : voir `docs/PHASES.md`.
