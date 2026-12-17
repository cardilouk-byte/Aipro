# GAYB AI — mobile (phase 8)

Base applicative Flutter (Android/iOS) qui consomme l'API GAYB CORE
(streaming SSE `/chat`), avec le thème futuriste de GAYB.

## État réel (aucune prétention)

Le code Dart est fourni et revu, mais **non compilé dans l'environnement de
développement du dépôt** (SDK Flutter absent du sandbox). Avant usage :

1. `flutter create . --org ai.gayb` dans ce dossier pour générer les
   plateformes `android/` et `ios/` (fichiers natifs, permissions).
2. Compiler : `flutter build apk` (Android) ; iOS exige Xcode + signature
   Apple (distribution uniquement par les mécanismes Apple officiels —
   aucune génération d'IPA universellement installable, conformément au
   cahier des charges, Partie 13).
3. Configurer l'URL du CORE : `flutter run --dart-define=GAYB_CORE_URL=http://<hôte>:8741`
   (10.0.2.2 = hôte depuis l'émulateur Android).

## Permissions à déclarer (après `flutter create`)

- Android (`android/app/src/main/AndroidManifest.xml`) : `INTERNET` ;
  `RECORD_AUDIO` et `CAMERA` seulement à l'arrivée des modules voix/vision
  mobiles, avec demande d'autorisation à l'exécution.
- iOS (`ios/Runner/Info.plist`) : `NSAppTransportSecurity` pour HTTP local
  en développement ; `NSCameraUsageDescription` / `NSMicrophoneUsageDescription`
  quand les modules correspondants seront implémentés.

## Fonctionnalités implémentées dans ce squelette

- Conversation streaming SSE avec GAYB CORE (événements typés, erreurs
  avec remède affichées).
- Thème sombre/cyan cohérent avec le bureau.

## Restant (dépend des phases 4–5 côté CORE)

- Micro (STT) et lecture vocale mobiles.
- Avatar 3D mobile (optimisé) — à concevoir après la phase 3 avancée.
- Synchronisation facultative multi-appareils.
