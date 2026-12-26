# Assistant de données IA

Pose une question en français, obtiens la réponse et le SQL qui l'a produite.

```text
question ─► Claude écrit un SELECT ─► SQLite l'exécute en lecture seule ─► Claude répond
                    ▲                               │
                    └──── erreur ? il corrige ◄─────┘
```

## Ce que le projet montre

**La sécurité est dans le code, pas dans le prompt.** Le modèle peut écrire n'importe quelle requête ; SQLite refuse tout ce qui n'est pas une lecture. La base est ouverte en lecture seule, un filtre bloque `DROP`, `ATTACH`, `PRAGMA` et les autres, et une requête est coupée après 3 secondes ou 100 lignes.

**La réponse est vérifiable.** Le SQL exécuté est toujours affiché sous la réponse.

**Les tests ne coûtent rien.** Ils passent par le vrai SDK Anthropic avec un serveur simulé : 22 tests, dont 12 tentatives d'écriture ou de contournement.

## Essayer

```bash
pip install -r requirements.txt
ant auth login   # ou définir ANTHROPIC_API_KEY, CLI ant : https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python -m assistant "Quelle ville a le plus gros chiffre d'affaires ?"
python -m assistant "Combien de clients ?" --base ma_base.db
```

Sans `--base`, une petite base de ventes fictive est créée. Chaque question fait des appels payants à l'API Claude. Le schéma de la base et les lignes lues sont envoyés à l'API : n'utilise pas de données confidentielles sans autorisation.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Limites

- Les tests couvrent le code autour du modèle, pas la justesse des réponses du modèle.
- Une question à la fois, sans mémoire de la précédente.
- SQLite uniquement.

**Technologies :** Python, SQLite, SDK Anthropic (tool use), pytest, GitHub Actions
