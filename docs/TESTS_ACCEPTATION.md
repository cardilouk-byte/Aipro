# Tests d'acceptation (Partie 18) — procédures et état

> Règle : aucun test n'est déclaré réussi sans exécution réelle. Les tests
> marqués « à exécuter » nécessitent une machine cible (Windows, modèle local
> installé, ou matériel caméra/micro) et ne doivent jamais être validés à
> partir du seul code.

## Automatisés (CI, exécution réelle à chaque push)

| Ce qui est prouvé | Preuve |
|---|---|
| Mémoire persistante (Test 6, socle) | `core/tests/test_memory.py` |
| Partie double, devises HTG/USD/EUR, balance équilibrée (Test 7, socle) | `core/tests/test_accounting.py` |
| Calculs exacts sans injection | `core/tests/test_tools.py` |
| Visèmes physiquement plausibles, pauses (Test 1, composante animation) | `apps/desktop/tests/visemes.test.ts` |
| Suivi du regard avec angles limités (Test 3, composante) | `apps/desktop/tests/eyeTracking.test.ts` |
| Génération réelle + persistance + diagnostic sans moteur (Test 5, socle) | `core/tests/test_chat_api.py` |
| Vision jamais simulée : échec explicite sans modèle (Test 4, contrat) | `core/tests/test_voice_vision.py` |

## À exécuter sur machine cible

**Test 1 — Conversation complète** : lancer CORE + `npm run tauri dev`,
parler via 🎤 (faster-whisper installé), vérifier transcription, réponse
vocale (pyttsx3) et synchronisation labiale pilotée par l'enveloppe audio.

**Test 2 — Interruption** : pendant la lecture vocale, cliquer « ✋ Interrompre
la voix » : l'audio se coupe et le robot repasse en écoute.

**Test 3 — Avatar** : sur écran avec GPU : clignement, suivi du curseur,
contact visuel au clic, expressions selon l'état.

**Test 4 — Caméra** : Vision → Activer la caméra (indicateur visible),
« Capturer et analyser » avec un modèle de vision installé (ex. qwen2.5vl).

**Test 5 — Hors ligne** : couper Internet, `ollama pull qwen2.5:7b` déjà fait :
le dialogue continue en local ; la barre d'état affiche « Mode local ».

**Test 6 — Mémoire** : enregistrer un projet dans Mémoire, fermer, rouvrir,
demander « retrouve le projet X » : rappel sémantique vérifiable.

**Test 7 — Comptabilité** : saisir une écriture déséquilibrée (rejet attendu
avec l'écart), puis une écriture correcte : balance équilibrée, résultats
en HTG avec taux affichés.

**Test 8 — Programmation** : fournir un projet dans la zone Fichiers, demander
une analyse : routage `code` + lecture réelle des fichiers.

**Test 9 — Recherche Internet** : Recherche → requête d'actualité : résultats
horodatés, sources cliquables ; hors ligne : message explicite.

**Test 10 — Installation** : `npm run tauri build` sur Windows, installer sur
une machine propre, exécuter les tests 1 à 9.
