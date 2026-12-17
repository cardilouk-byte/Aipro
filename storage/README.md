# Conventions de stockage et de sécurité

## Emplacements (déjà en vigueur)

- Base SQLite : `~/.gayb/gayb.db` — tables : conversations, messages, memories,
  documents, audit_log, embeddings, tasks.
- Paramètres : `~/.gayb/settings.json` (chmod 600, clés API masquées en lecture).
- Journaux : `~/.gayb/logs/gayb-core-YYYYMMDD.log` (rotation 2 Mo, 7 fichiers).

## Règles de sécurité (Partie 14)

1. Fail-closed : capacité inconnue = refus (`security/permissions.py`).
2. Toute action importante est journalisée dans `audit_log`.
3. Aucun envoi automatique de données locales vers le cloud ; les seules
   requêtes sortantes vont aux fournisseurs explicitement configurés.
4. La mémoire n'est modifiée que par une intention explicite (API ou interface) ;
   chaque écriture est auditable.

## Planifié (phase Sécurité)

- Chiffrement au repos des clés API (DPAPI sur Windows, keystore équivalent).
- Verrouillage applicatif par code/PIN.
- Vue « connexions réseau » listant les flux sortants réels.
