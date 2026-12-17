# Phases de développement — état réel

> Règle du cahier des charges (Partie 16) : aucune capacité n'est déclarée
> terminée sans exécution réelle. Ce tableau distingue **implémenté** (code +
> tests exécutés), **partiel** et **planifié** (rien de simulé).

## Phase 1 — Fondations : ✅ implémentée

- Architecture modulaire du monorepo (Partie 12.2).
- Interface principale : navigation 11 modules, écran d'accueil, barre d'état
  (cerveau IA / mode / CORE).
- Configuration initiale et paramètres persistants (`~/.gayb/settings.json`).
- Journalisation rotative + journal d'audit en base.
- Shell Tauri 2 (fenêtre native, CSP restrictives vers 127.0.0.1:8741).

Vérifié : `tsc --noEmit`, build Vite, tests vitest, tests pytest, CI GitHub Actions.

## Phase 2 — Intelligence : ✅ implémentée (socle)

- GAYB CORE ENGINE : orchestration complète classification → routage →
  génération → mémoire (aucune réponse prédéfinie).
- Multi-modèles : Ollama (local, streaming NDJSON) + Gemini + Claude + Groq
  (cloud, streaming SSE), sélection automatique par tâche et disponibilité.
- Mémoire persistante : conversations, messages, mémoire structurée en 9
  catégories, base vectorielle locale (embeddings Ollama ou hachage hors ligne).
- Diagnostic de récupération en cas d'absence de moteur (exigence 3.3).

## Phase 3 — Avatar robotique : ✅ implémentée (socle)

- Tête robotique 3D procédurale riggée — matériaux métalliques PBR, identité
  originale, aucune reproduction d'éléments protégés.
- Animation permanente : clignement naturel, respiration, micro-mouvements,
  12 états visuels, poses par état.
- Suivi du curseur (tête + yeux, angles limités, lissage), contact visuel au clic.
- **Lipsync à deux sources** : visèmes depuis le texte (réponses écrites) ou
  depuis l'enveloppe d'amplitude réelle du WAV TTS (`speakWithEnvelope`).

## Phase 4 — Voix : ✅ implémentée (locales optionnelles)

- STT : faster-whisper local (`POST /voice/transcribe`, WAV PCM16), langue
  détectée ; sans backend : erreur explicite + procédure d'installation.
- TTS : pyttsx3 local (`POST /voice/speak`), renvoie le WAV **et** l'enveloppe
  d'amplitude réelle (en-têtes X-Envelope) → lipsync audio dans l'interface.
- VAD : segments de parole (`POST /voice/activity`).
- Interface : bouton 🎤 (enregistrement → transcription → envoi), bouton
  « ✋ Interrompre la voix » (exigence 5.4), statut des backends affiché.

Vérifié : tests de l'enveloppe WAV réelle, échecs explicites sans backend ;
pipeline complet à valider avec micro/casque sur machine cible (Test 1).

## Phase 5 — Vision : ✅ implémentée (modèle local requis)

- `POST /vision/analyze` : image → modèle de vision Ollama réellement installé
  (qwen2.5vl, llava…), détection automatique du modèle ; jamais simulé, jamais
  d'envoi cloud automatique ; images non persistées.
- Interface Vision : caméra sur action explicite, indicateur permanent de
  caméra active, capture + question libre.

## Phase 6 — Outils & expertises : ✅ implémentée (socle)

- **Comptabilité (8.2)** : journal en partie double validée, plan comptable
  extensible (base SYSCOHADA), grand livre à solde progressif, balance,
  compte de résultat, bilan simplifié, multi-devises HTG/USD/EUR avec taux
  explicites et modifiables ; chaque état expose sa formule.
- **Fichiers** : accès confiné à une zone autorisée (anti-traversée), lecture
  libre, écriture/suppression avec confirmation explicite + audit.
- **Calculs** : évaluateur AST sûr (pas d'`eval`), constantes et fonctions usuelles.
- Interface Comptabilité complète et Fichiers complète.

Vérifié : 10 tests comptabilité (équilibres, conversions, états), tests
confinement/permissions, tests anti-injection des calculs.

## Phase 7 — Internet : ✅ implémentée (socle)

- `GET /web/search` : résultats horodatés avec sources (DuckDuckGo, sans clé).
- `POST /web/fetch` : lecture de page (texte extrait, tronqué explicitement).
- Intégration orchestrateur : tâches `research` → recherche réelle injectée
  dans le contexte avec consigne « citer comme sources externes » ; échec
  réseau = signalé explicitement, jamais un silence.

## Phase 8 — Mobile : ◐ squelette fourni

`apps/mobile` : application Flutter (streaming SSE `/chat`, thème GAYB).
Non compilée ici (SDK Flutter absent du sandbox) — procédure complète dans
`apps/mobile/README.md` : `flutter create`, permissions, build APK, contraintes
iOS (signature Apple officielle uniquement).

## Phase 9 — Tests & distribution : ◐ en place

- CI GitHub Actions : ruff + pytest (core), tsc + vitest + build (interface).
- Procédures d'acceptation Partie 18 : `docs/TESTS_ACCEPTATION.md`.
- Installateur Windows : `npm run tauri build` (NSIS) — à exécuter sur machine
  Windows : `installers/README.md` (signature, icônes, mises à jour).

## Tests d'acceptation (Partie 18)

Voir `docs/TESTS_ACCEPTATION.md` : la matrice complète (automatisés en CI vs
à exécuter sur machine cible). Rien n'est déclaré réussi sans exécution réelle.
