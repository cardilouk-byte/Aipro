# Phases de développement — état réel

> Règle du cahier des charges (Partie 16) : aucune capacité n'est déclarée
> terminée sans exécution réelle. Ce tableau distingue **implémenté** (code +
> tests exécutés), **partiel** et **planifié** (rien de simulé).

## Phase 1 — Fondations : ✅ implémentée

- Architecture modulaire du monorepo (Partie 12.2).
- Interface principale : navigation 7 modules, écran d'accueil, barre d'état
  (cerveau IA / mode / CORE).
- Configuration initiale et paramètres persistants (`~/.gayb/settings.json`).
- Journalisation rotative + journal d'audit en base.
- Shell Tauri 2 (fenêtre native, CSP restrictives vers 127.0.0.1:8741).

Vérifié : `tsc --noEmit`, build Vite, 11 tests vitest, 23 tests pytest.

## Phase 2 — Intelligence : ✅ implémentée (socle)

- GAYB CORE ENGINE : orchestration complète classification → routage →
  génération → mémoire (aucune réponse prédéfinie).
- Multi-modèles : Ollama (local, streaming NDJSON) + Gemini + Claude + Groq
  (cloud, streaming SSE), sélection automatique par tâche et disponibilité.
- Mémoire persistante : conversations, messages, mémoire structurée en 9
  catégories (consultable/modifiable/supprimable/exportable), base vectorielle
  locale (embeddings Ollama ou hachage déterministe hors ligne).
- Diagnostic de récupération en cas d'absence de moteur (exigence 3.3),
  téléchargement de modèles avec progression réelle.

Vérifié : 23 tests pytest (orchestrateur avec fournisseurs simulés, mémoire,
routage, diagnostics, API SSE), smoke test réel du serveur.

## Phase 3 — Avatar robotique : ✅ implémentée (socle)

- Tête robotique 3D procédurale riggée (mâchoire, paupières, sourcils, yeux,
  cou) — matériaux métalliques PBR, identité originale.
- Animation permanente : clignement naturel, respiration, micro-mouvements,
  visèmes avec ouverture mâchoire + largeur bouche, 12 états visuels.
- Suivi du curseur (tête + yeux, angles limités, lissage), contact visuel au
  clic, poses par état.

Vérifié : 11 tests vitest (visèmes, suivi du regard) ; rendu réel Three.js à
valider visuellement sur machine avec GPU (Test 3 de la Partie 18).

## Phases 4 à 9 : planifiées (aucun module simulé)

| Phase | Contenu | Dépendances |
|---|---|---|
| 4 — Voix | Whisper local, TTS local, interruption, conversation continue | modèles STT/TTS, flux audio (pour visèmes temps réel) |
| 5 — Vision | webcam, analyse d'images, reconnaissance consentie | modèle de vision local |
| 6 — Outils & expertises | ACTION ENGINE + module comptabilité (gourde/USD/EUR), code, économie | registre de permissions déjà en place |
| 7 — Internet | recherche web, sources, audio/vidéo | accès réseau autorisé |
| 8 — Mobile | Flutter Android/iOS | projets natifs |
| 9 — Distribution | installateur NSIS signé, tests d'acceptation Partie 18 | machine Windows |

## Tests d'acceptation (Partie 18) — couverture actuelle

| Test | État |
|---|---|
| 1 Conversation | partiel : dialogue réel + animation bouche ; voix → phase 4 |
| 2 Interruption | planifié (phase 4) |
| 3 Avatar | partiel : animations réelles ; validation visuelle machine GPU |
| 4 Caméra | planifié (phase 5) |
| 5 Hors ligne | partiel : chaîne locale Ollama complète ; à exécuter avec modèle installé |
| 6 Mémoire | ✅ persistance testée (pytest) + interface |
| 7 Comptabilité | planifié (phase 6) |
| 8 Programmation | partiel : routage `code` opérationnel |
| 9 Recherche Internet | planifié (phase 7) |
| 10 Installation | planifié (phase 9, installateur NSIS) |
