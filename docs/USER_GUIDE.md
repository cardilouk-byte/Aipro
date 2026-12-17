# Guide utilisateur — GAYB AI

## Premier démarrage

1. Lancez GAYB CORE (voir docs/INSTALLATION.md), puis l'application.
2. L'écran **Accueil** exécute le diagnostic : RAM, disque, GPU, Internet,
   moteurs disponibles. Suivez les remédiations proposées si un point est rouge.
3. Allez dans **Modèles IA** : téléchargez un modèle local (ex. : `qwen2.5:7b`)
   et cliquez « utiliser ». La barre d'état passe en « Mode local ».

## Parler à GAYB

- **Assistant** : écrivez, ou cliquez 🎤 puis « Arrêter l'écoute » : votre
  parole est transcrite localement puis envoyée. GAYB répond par écrit et,
  si le TTS est installé, à voix haute — sa bouche suit l'amplitude réelle
  de l'audio.
- **Interrompre** : bouton « ✋ Interrompre la voix » pendant qu'il parle.
- Sur chaque page, GAYB **suit votre curseur du regard** ; cliquez sur son
  visage pour un contact visuel direct.

## Ce que GAYB sait faire aujourd'hui

| Besoin | Où |
|---|---|
| Dialoguer, calculer, expliquer (modèle local ou cloud) | Assistant |
| Retrouver une information récente **avec ses sources** | Recherche |
| Analyser une scène via la caméra (modèle de vision installé) | Vision |
| Tenir une comptabilité en partie double (HTG/USD/EUR) | Comptabilité |
| Retenir des informations, les rechercher sémantiquement, tout exporter | Mémoire |
| Suivre vos tâches et projets | Projets |
| Calculs exacts, état des moteurs | Outils |
| Lire/écrire des fichiers dans sa zone autorisée (confirmations) | Fichiers |
| Historique complet des conversations | Conversations |
| Vérifier qui a fait quoi (audit) | Sécurité |

## Principes de confidentialité

- Tout est stocké localement (`~/.gayb/`). Aucun envoi automatique vers le cloud.
- La caméra et le micro ne s'activent que par votre action, avec indicateur visible.
- Les images analysées ne sont pas enregistrées.
- Chaque action importante est inscrite au **journal d'audit** (page Sécurité).
- Vous pouvez exporter (Mémoire → Exporter) ou supprimer chaque souvenir.

## Comptabilité en pratique

1. Ajustez les taux de change (bouton « Taux de change ») avant tout traitement.
2. Saisissez une écriture : au moins deux lignes, débits = crédits. Une
   écriture déséquilibrée est **refusée avec le montant de l'écart**.
3. Consultez balance, compte de résultat et bilan ; les soldes sont convertis
   en HTG selon les taux actifs, affichés sous les tableaux.

## Résolution des problèmes

| Symptôme | Solution |
|---|---|
| « GAYB CORE injoignable » | Lancez `uvicorn gayb.main:app --port 8741` |
| « Aucun moteur IA » avec remède | Installez Ollama + un modèle (page Modèles IA) |
| « STT/TTS non installé » | `pip install -e ".[voice]"` dans `core/` |
| Analyse d'image refusée | Installez un modèle de vision : `ollama pull qwen2.5vl:7b` |
| Recherche Internet échoue | Pas de connexion : GAYB répond depuis ses connaissances et le signale |
