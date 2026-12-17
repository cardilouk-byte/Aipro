# Modules planifiés (phases 4 à 7)

> Partie 16 : pas de modules vides ni de boutons décoratifs. Ces dossiers ne
> contiennent volontairement **aucun code simulé** : chacun décrit son contrat
> d'entrée et sera implémenté et testé lors de sa phase.

## audio/ (phase 4)
- `speech_to_text` : Whisper (ou équivalent local) → transcription fr/créole.
- `text_to_speech` : voix locale configurable, débit réglable, interruption.
- `voice_activity` : détection de silence/fin de phrase, conversation continue.
- `audio_analysis` : rythme, pauses, volume (jamais présenté comme certitude
  émotionnelle — exigence 5.2).

## vision/ (phase 5)
- `camera` : accès après autorisation explicite + indicateur visuel permanent.
- `image_analysis` / `object_detection` : modèle de vision local compatible.
- `video_analysis` : description d'événements, jamais d'enregistrement à l'insu.
- Reconnaissance de personnes : uniquement par inscription volontaire.

## tools/ (phase 6)
- `filesystem`, `applications`, `browser`, `calculations` : consommeront le
  registre de permissions fail-closed déjà implémenté
  (`core/gayb/security/permissions.py`) — toute opération sensible demandera
  une confirmation explicite.

## expertise/ (phase 6)
- `accounting` : journal, grand livre, balance, bilan, rapprochement ;
  calculs exacts vérifiables, multi-devises (HTG, USD, EUR), référentiels
  configurables ; distinction hypothèses / données confirmées.
- `finance`, `economics`, `programming`, `education` : modules spécialisés
  adossés au routage de tâches existant.
