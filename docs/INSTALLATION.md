# Installation et configuration

## 1. Prérequis

- **Windows 10/11** (cible principale), Node.js ≥ 20, Python ≥ 3.10, Rust ≥ 1.77.
- **Ollama** (https://ollama.com) pour le mode hors ligne.

## 2. GAYB CORE (backend)

```bash
cd core
python -m venv .venv
.venv\Scripts\activate          # Windows (bash : source .venv/bin/activate)
pip install -e ".[dev]"
uvicorn gayb.main:app --host 127.0.0.1 --port 8741
```

Vérification : http://127.0.0.1:8741/health doit répondre
`{"status":"ok","mode":"...","version":"0.1.0"}`.

## 3. Interface (application native)

```bash
cd apps/desktop
npm install
npm run tauri dev     # fenêtre native en développement
npm run tauri build   # installateur NSIS Windows (src-tauri/target/release/bundle)
npm run dev           # variante navigateur pour le développement rapide
```

GAYB CORE doit être lancé pour que l'interface affiche des données réelles ;
sinon, la barre d'état indique « GAYB CORE injoignable » (aucune donnée fictive).

## 4. Modèles locaux (mode hors ligne)

### Choix du modèle selon la machine

Le diagnostic intégré (`Accueil → Diagnostic système`, ou `GET /diagnostics`)
détecte RAM, disque, GPU et propose des modèles adaptés :

| Profil | RAM | Modèle recommandé | Taille |
|---|---|---|---|
| économique | 4–6 Go | `gemma2:2b` ou `qwen2.5:3b` | 1,6–2 Go |
| standard | 8 Go | `qwen2.5:7b` | ~4,7 Go |
| performant | 16 Go | `llama3.1:8b` / `qwen2.5:14b` | 5–9 Go |

### Téléchargement

Deux voies équivalentes :

```bash
ollama pull qwen2.5:7b
```

ou dans l'interface : **Modèles IA → Télécharger un modèle local** (progression
réelle affichée). Puis sélectionnez le modèle (même page, bouton « utiliser »).

### Vérification d'intégrité

```bash
ollama list                 # modèle présent et taille
curl http://127.0.0.1:11434/api/tags
```

L'interface `Modèles IA` reflète exactement cette liste ; un modèle absent y
apparaît comme indisponible.

## 5. Voix (phase 4, optionnel mais recommandé)

```bash
cd core
pip install -e ".[voice]"     # faster-whisper + pyttsx3
```

- Premier lancement de Whisper : téléchargement du modèle choisi (tiny/base).
- Windows : voix SAPI natives disponibles ; Linux : `apt install espeak`.
- Vérification : `GET http://127.0.0.1:8741/voice/status` → `stt.available`,
  `tts.available`. Sans backend, l'interface affiche la procédure exacte.

## 6. Vision (phase 5)

Installez un modèle de vision : `ollama pull qwen2.5vl:7b` (ou `llava:7b`).
Vérification : `GET /vision/status` → modèle détecté automatiquement.

## 7. Mode connecté (optionnel)

**Paramètres → Fournisseurs** : collez la clé Gemini, Anthropic ou Groq de votre
choix. Les clés sont stockées localement (`~/.gayb/settings.json`, chmod 600),
masquées en lecture (`…`) et transmises uniquement au fournisseur concerné.

## 8. Données, sauvegarde et restauration

Tout l'état utilisateur est dans `~/.gayb/` :

| Fichier | Contenu | Sauvegarde |
|---|---|---|
| `gayb.db` | conversations, mémoire, audit | copier le fichier (CORE arrêté) |
| `settings.json` | paramètres et clés | copier (hors session partagée) |
| `logs/` | journaux | optionnel |

Restauration : réinstaller l'application, puis recopier le dossier `~/.gayb/`.
La mémoire est aussi exportable en JSON depuis **Mémoire → Exporter**.

## 9. Désinstallation

Supprimer le dossier d'installation Windows (désinstallateur NSIS) et, si
souhaité, `~/.gayb/` pour effacer toutes les données locales.
