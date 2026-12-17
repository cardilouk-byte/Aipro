# Module avatar

Implémentation : `apps/desktop/src/avatar/` (le rendu vit dans l'application de
bureau, qui partage le même bundle React). Ce dossier contiendra à terme les
assets du modèle 3D complet (corps, bras) lorsque le rigging sera réalisé.

## Conformité au cahier des charges (Partie 2)

| Exigence | Implémentation | Fichier |
|---|---|---|
| Visage robotique 3D, métaux réalistes, identité originale | tête procédurale PBR (crête + pods, aucun élément JARVIS/Iron Man) | `robotHead.ts` |
| Clignement naturel | minuteur aléatoire 1,8–5,4 s, courbe sinusoïdale 160 ms | `engine.ts` |
| Bouche synchronisée (visèmes) | timeline A/E/I/O/U/M/F/L, pauses de ponctuation, enveloppe attaque/relâchement | `visemes.ts` |
| Mouvements de tête | rotations amorties + balancement organique | `engine.ts` |
| Suivi du curseur / contact visuel | tête ±29°, part oculaire dédiée, clic = regard direct 3 s | `eyeTracking.ts` |
| 12 états visuels | machine à états avec couleurs d'accent et poses dédiées | `engine.ts` |
| Pas d'image statique ni boucle vidéo | rendu Three.js continu, tout est animé | `engine.ts` |

## Limite documentée (Partie 16 : pas de fausse capacité)

La synchronisation labiale actuelle est dérivée du **texte** généré. La phase 4
(voix) la remplacera par une dérivation du flux audio réel (analyse phonétique
→ visèmes), sans changer le contrat `VisemeTimeline`.

## Améliorations prévues (phase 3+)

- Modèle GLB riggé complet (corps, bras, gestes) chargé par `robotHead.ts`.
- Expressions composées (réflexion + écoute) et gestes de la main.
- Calibrage du suivi du regard selon la position réelle de l'avatar à l'écran.
