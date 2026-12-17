# Installateurs et distribution (phase 9)

## Windows

```bash
cd apps/desktop
npm install
npm run tauri build
```

Produit (à exécuter sur une machine Windows — non réalisable dans le sandbox
de développement Linux) :

- `src-tauri/target/release/bundle/nsis/GAYB AI_0.1.0_x64-setup.exe`
  (assistant d'installation, raccourcis, désinstallation propre)
- `src-tauri/target/release/bundle/nsis/GAYB AI_0.1.0_x64_en-US.msi` (si activé)

Avant la distribution publique :

1. Générer le jeu d'icônes complet : `npm run tauri icon chemin/vers/icon.png`
   (l'icône de base est fournie dans `src-tauri/icons/`).
2. Signer l'installateur (certificat de signature de code), puis configurer
   les variables Tauri de signature : voir
   https://tauri.app/distribute/sign-windows/ .
3. Mises à jour : activer le plugin `tauri-plugin-updater` avec un endpoint
   de versions signé.

### Assistant d'installation des modèles IA

Après l'installation, au premier lancement, l'écran d'accueil exécute le
diagnostic intégré et propose les modèles adaptés à la machine
(Modèles IA → Télécharger) : détection RAM/GPU/disque réelle, aucune taille
de modèle supposée.

## Android / iOS

Voir `apps/mobile/README.md` : le squelette Flutter exige `flutter create`
pour générer les plateformes, puis compilation sur machine de build.
iOS : signature Apple officielle uniquement.
