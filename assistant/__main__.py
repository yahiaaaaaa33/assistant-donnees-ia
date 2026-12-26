"""python -m assistant "Quel est le chiffre d'affaires par ville ?" """

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import anthropic

from assistant.agent import ReponseImpossible, demander
from assistant.base import Base
from assistant.demo import creer


def main() -> int:
    a = argparse.ArgumentParser(prog="assistant", description="Interroger une base SQLite en français.")
    a.add_argument("question")
    a.add_argument("--base", type=Path, help="base SQLite (par défaut : une base de ventes fictive)")
    o = a.parse_args()
    if o.base is None:
        o.base = Path("demo.db")
        creer(o.base)

    try:
        base = Base(o.base)
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    try:
        r = demander(o.question, base, anthropic.Anthropic())
    except ReponseImpossible as e:
        print(e, file=sys.stderr)
        return 1
    except TypeError as e:  # le SDK signale ainsi l'absence totale d'identifiants
        if "authentication" not in str(e):
            raise
        print("Aucun identifiant : lance « ant auth login » ou définis ANTHROPIC_API_KEY.", file=sys.stderr)
        return 1
    except anthropic.AuthenticationError:
        print("Clé API refusée : vérifie ANTHROPIC_API_KEY.", file=sys.stderr)
        return 1
    except anthropic.RateLimitError:
        print("Trop de requêtes : réessaie dans un instant.", file=sys.stderr)
        return 1
    except anthropic.APIStatusError as e:
        print(f"Erreur de l'API ({e.status_code}) : {e.message}", file=sys.stderr)
        return 1
    except anthropic.APIConnectionError:
        print("Connexion à l'API impossible.", file=sys.stderr)
        return 1
    finally:
        base.fermer()

    print(r.texte)
    for sql in r.requetes:
        print(f"\n[SQL] {sql}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
