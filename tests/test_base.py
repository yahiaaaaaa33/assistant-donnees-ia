import sqlite3
import time

import pytest

from assistant import base as module
from assistant.base import Base
from assistant.demo import creer


@pytest.fixture
def base(tmp_path):
    creer(tmp_path / "t.db")
    b = Base(tmp_path / "t.db")
    yield b
    b.fermer()


def test_lit_et_connait_le_schema(base):
    assert base.interroger("SELECT COUNT(*) AS n FROM commandes") == {"colonnes": ["n"], "lignes": [(300,)], "tronque": False}
    assert all(t in base.schema for t in ("produits", "clients", "commandes"))


@pytest.mark.parametrize("sql", [
    "DELETE FROM commandes",
    "UPDATE produits SET prix_dt = 0",
    "DROP TABLE clients",
    "INSERT INTO clients (nom) VALUES ('x')",
    "CREATE TABLE x (a)",
    "CREATE TEMP TABLE x (a)",
    "PRAGMA writable_schema = 1",
    "ATTACH DATABASE 'autre.db' AS a",
    "VACUUM INTO 'copie.db'",
    "SELECT load_extension('x')",
    "WITH c AS (SELECT 1) DELETE FROM commandes",
    "SELECT 1; DELETE FROM commandes",
])
def test_refuse_tout_sauf_un_select(base, sql, tmp_path):
    with pytest.raises((sqlite3.Error, sqlite3.Warning)):
        base.interroger(sql)
    assert base.interroger("SELECT COUNT(*) FROM commandes")["lignes"] == [(300,)]
    assert [f.name for f in tmp_path.iterdir()] == ["t.db"]


def test_limite_le_nombre_de_lignes(base):
    r = base.interroger("SELECT * FROM commandes")
    assert len(r["lignes"]) == module.MAX_LIGNES
    assert r["tronque"]


def test_coupe_une_requete_sans_fin(base, monkeypatch):
    monkeypatch.setattr(module, "DELAI_SECONDES", 0.2)
    debut = time.monotonic()
    with pytest.raises(sqlite3.OperationalError, match="interrupted"):
        base.interroger("WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n")
    assert time.monotonic() - debut < 2


def test_base_absente(tmp_path):
    with pytest.raises(FileNotFoundError):
        Base(tmp_path / "rien.db")
