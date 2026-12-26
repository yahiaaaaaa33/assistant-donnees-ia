"""Crée une petite base de ventes fictive pour essayer l'assistant."""

from __future__ import annotations

import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

PRODUITS = [("Clavier", "Informatique", 80), ("Écran", "Informatique", 620), ("Souris", "Informatique", 35),
            ("Chaise", "Mobilier", 410), ("Bureau", "Mobilier", 750), ("Lampe", "Mobilier", 65)]
VILLES = ["Nabeul", "Tunis", "Sousse", "Sfax"]


def creer(chemin: Path, graine: int = 3) -> None:
    rng = random.Random(graine)
    chemin.unlink(missing_ok=True)
    with closing(sqlite3.connect(chemin)) as cnx, cnx:
        cnx.executescript("""
            CREATE TABLE produits (id INTEGER PRIMARY KEY, nom TEXT, categorie TEXT, prix_dt REAL);
            CREATE TABLE clients (id INTEGER PRIMARY KEY, nom TEXT, ville TEXT);
            CREATE TABLE commandes (
                id INTEGER PRIMARY KEY, client_id INTEGER REFERENCES clients(id),
                produit_id INTEGER REFERENCES produits(id), quantite INTEGER, date_commande TEXT -- AAAA-MM-JJ
            );
        """)
        cnx.executemany("INSERT INTO produits (nom, categorie, prix_dt) VALUES (?, ?, ?)", PRODUITS)
        cnx.executemany("INSERT INTO clients (nom, ville) VALUES (?, ?)",
                        [(f"Client {n:02d}", rng.choice(VILLES)) for n in range(1, 21)])
        cnx.executemany(
            "INSERT INTO commandes (client_id, produit_id, quantite, date_commande) VALUES (?, ?, ?, ?)",
            [(rng.randint(1, 20), rng.randint(1, 6), rng.randint(1, 5),
              (date(2026, 1, 1) + timedelta(days=rng.randrange(181))).isoformat()) for _ in range(300)])
