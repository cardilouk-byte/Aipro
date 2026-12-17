# Architecture technique — GAYB AI

## Vue d'ensemble

```
┌──────────────────────────────────────────────────────────────────┐
│  apps/desktop — Application native (Tauri 2)                     │
│  ┌────────────────────┐  ┌─────────────────────────────────────┐ │
│  │ React + TypeScript │  │ Avatar 3D (Three.js)                │ │
│  │ pages · state      │  │ rig procédural · visèmes · regard   │ │
│  └─────────┬──────────┘  └─────────────────────────────────────┘ │
└────────────┼─────────────────────────────────────────────────────┘
             │ HTTP + SSE (127.0.0.1:8741)
┌────────────▼─────────────────────────────────────────────────────┐
│  GAYB CORE ENGINE — core/ (Python + FastAPI)                     │
│  orchestrator → router → providers (Ollama local, cloud)         │
│  memory (SQLite + vector store) · context · diagnostics · audit  │
└────────────┬─────────────────────────────────────────────────────┘
             │
   ┌─────────▼─────────┐        ┌──────────────────────────────┐
   │ Ollama (local)    │        │ Cloud optionnel : Gemini,    │
   │ 127.0.0.1:11434   │        │ Claude, Groq (clés locales)  │
   └───────────────────┘        └──────────────────────────────┘
```

## Flux d'une requête (pipeline réel, aucun if/else décoratif)

1. L'utilisateur envoie un message (interface ou API `POST /chat`).
2. **Orchestrator** persiste le message (mémoire conversationnelle) et l'indexe
   dans la base vectorielle.
3. **Router** classe la tâche (indices linguistiques fr/créole testables) et
   classe les fournisseurs : préférence par type de tâche + disponibilité
   réellement vérifiée (health checks) + préférence locale (offline-first).
4. **ContextBuilder** assemble le prompt système (personnalité + rappels de
   mémoire sémantique + fenêtre de conversation).
5. Le fournisseur retenu streame la réponse ; chaque fragment est relayé en
   événement SSE. À la fin : persistance, indexation vectorielle, audit.
6. En cas d'échec : fournisseur suivant, puis si tous échouent, événement
   `error` contenant les échecs détaillés et une procédure de récupération
   (exigence 3.3 : jamais un simple « aucun modèle disponible »).

## Modules GAYB CORE

| Module | Rôle | Fichiers |
|---|---|---|
| intelligence | orchestration, routage, fournisseurs | `gayb/intelligence/` |
| memory | SQLite, conversations, mémoire structurée, vecteurs | `gayb/memory/` |
| context | construction de contexte | `gayb/context/builder.py` |
| diagnostics | RAM, disque, GPU, Internet, fournisseurs, remédiations | `gayb/diagnostics.py` |
| security | audit + registre de permissions fail-closed | `gayb/security/` |
| api | REST + SSE | `gayb/api/` |

## Module avatar

Implémentation : `apps/desktop/src/avatar/`

- `robotHead.ts` : tête robotique **procédurale** (géométries paramétriques,
  matériaux PBR métalliques, crête et pods latéraux originaux). Chaque partie
  mobile est référencée dans un rig : yeux, paupières, sourcils, mâchoire, cou.
- `engine.ts` : boucle de rendu, machine à états (12 états visuels exigés),
  clignement aléatoire naturel (1,8–5,4 s), mouvements amortis, respiration,
  micro-expressions, poses par état.
- `visemes.ts` : texte → timeline de visèmes (A/E/I/O/U/M/F/L + pauses de
  ponctuation), échantillonnage avec enveloppe d'attaque/relâchement.
- `eyeTracking.ts` : curseur → angles tête + yeux, limites réalistes
  (±29° tête), lissage (décalage naturel exigé par la Partie 2.5).

Le suivi du curseur et le contact visuel au clic sont actifs sur toutes les
pages. La synchronisation labiale est dérivée du texte (limite documentée :
la phase 4 la dérivamera du flux audio réel via Whisper/TTS).

## Stockage et confidentialité

- Base SQLite : `~/.gayb/gayb.db` (WAL), jamais versionnée.
- Paramètres : `~/.gayb/settings.json` (chmod 600) — **limite documentée** :
  le chiffrement au repos des clés API est planifié pour la phase Sécurité.
- Journaux : `~/.gayb/logs/` (rotation 7 jours).
- Aucune donnée locale n'est envoyée vers un serveur externe ; seules les
  requêtes vers les fournisseurs explicitement configurés quittent la machine.

## Contrat API principal

| Endpoint | Description |
|---|---|
| `GET /health` | état du moteur (`local` / `cloud` / `none`) |
| `GET /diagnostics` | vérifications + remédiations + modèles recommandés |
| `POST /chat` | conversation en streaming SSE (événements typés) |
| `GET/POST/PATCH/DELETE /chat/conversations…` | historique persistant |
| `GET/POST/DELETE /memory`, `GET /memory/search`, `GET /memory/export` | mémoire structurée + sémantique |
| `GET /models`, `POST /models/pull`, `POST /models/select` | gestion réelle des modèles |
| `GET/PUT /settings` | configuration (clés masquées en lecture) |
| `GET /audit` | journal d'audit |
