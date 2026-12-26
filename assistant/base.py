"""Accès en lecture seule à la base.

La sécurité ne repose pas sur le prompt : SQLite refuse lui-même toute écriture,
quelle que soit la requête produite par le modèle.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

MAX_LIGNES = 100
DELAI_SECONDES = 3.0
AUTORISES = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def _autoriser(action: int, arg1: str | None, arg2: str | None, *_: object) -> int:
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() == "load_extension":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK if action in AUTORISES else sqlite3.SQLITE_DENY


class Base:
    def __init__(self, chemin: Path) -> None:
        if not chemin.is_file():
            raise FileNotFoundError(f"Base introuvable : {chemin}")
        self._cnx = sqlite3.connect(f"{chemin.resolve().as_uri()}?mode=ro", uri=True)
        self.schema = "\n".join(
            sql for (sql,) in self._cnx.execute(
                "SELECT sql FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        )
        self._cnx.set_authorizer(_autoriser)

    def fermer(self) -> None:
        self._cnx.close()

    def interroger(self, sql: str) -> dict:
        """Exécute un SELECT. Lève sqlite3.Error si la requête est refusée, fausse ou trop longue."""
        fin = time.monotonic() + DELAI_SECONDES
        self._cnx.set_progress_handler(lambda: time.monotonic() > fin, 10_000)
        try:
            curseur = self._cnx.execute(sql)
            lignes = curseur.fetchmany(MAX_LIGNES + 1)
            colonnes = [c[0] for c in curseur.description or []]
        finally:
            self._cnx.set_progress_handler(None, 0)
        return {"colonnes": colonnes, "lignes": lignes[:MAX_LIGNES], "tronque": len(lignes) > MAX_LIGNES}


def en_json(resultat: dict) -> str:
    return json.dumps(resultat, ensure_ascii=False, default=str)
