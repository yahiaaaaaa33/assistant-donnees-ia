"""Teste la boucle complète avec le vrai SDK et un serveur simulé : aucun appel réseau, aucun coût."""

import json

import anthropic
import httpx2
import pytest

from assistant.agent import ReponseImpossible, demander
from assistant.base import Base
from assistant.demo import creer


@pytest.fixture
def base(tmp_path):
    creer(tmp_path / "t.db")
    b = Base(tmp_path / "t.db")
    yield b
    b.fermer()


def appel(sql, n=1):
    return [{"type": "tool_use", "id": f"toolu_{n}", "name": "requete_sql", "input": {"sql": sql}}], "tool_use"


def texte(t, arret="end_turn"):
    return [{"type": "text", "text": t}], arret


def client_simule(*tours):
    recues, suite = [], iter(tours)

    def serveur(requete):
        recues.append(json.loads(requete.content))
        contenu, arret = next(suite)
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": contenu,
            "stop_reason": arret, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}})

    http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(serveur))
    return anthropic.Anthropic(api_key="test", http_client=http), recues


def resultat(requete):
    contenu = requete["messages"][-1]["content"][0]["content"]
    return json.loads(contenu if isinstance(contenu, str) else contenu[0]["text"])


def test_question_sql_reponse(base):
    sql = "SELECT COUNT(*) AS n FROM commandes"
    client, recues = client_simule(appel(sql), texte("Il y a 300 commandes."))
    r = demander("Combien de commandes ?", base, client)
    assert (r.texte, r.requetes) == ("Il y a 300 commandes.", [sql])
    assert "CREATE TABLE commandes" in recues[0]["system"]
    assert resultat(recues[1]) == {"colonnes": ["n"], "lignes": [[300]], "tronque": False}


def test_erreur_sql_renvoyee_au_modele_qui_corrige(base):
    client, recues = client_simule(
        appel("SELECT x FROM commandes"), appel("SELECT COUNT(*) FROM commandes", 2), texte("300."))
    assert len(demander("Combien ?", base, client).requetes) == 2
    assert "no such column" in resultat(recues[1])["erreur"]


def test_ecriture_demandee_par_le_modele_est_bloquee(base):
    client, recues = client_simule(appel("DROP TABLE commandes"), texte("Je ne peux que lire la base."))
    demander("Supprime les commandes", base, client)
    assert "not authorized" in resultat(recues[1])["erreur"]
    assert base.interroger("SELECT COUNT(*) FROM commandes")["lignes"] == [(300,)]


@pytest.mark.parametrize("tour", [texte("", "refusal"), texte("Réponse coup", "max_tokens")])
def test_refus_ou_reponse_coupee_signales(base, tour):
    client, _ = client_simule(tour)
    with pytest.raises(ReponseImpossible):
        demander("?", base, client)


def test_boucle_sans_fin_arretee(base):
    client, recues = client_simule(*[appel("SELECT 1", n) for n in range(20)])
    with pytest.raises(ReponseImpossible):
        demander("?", base, client)
    assert len(recues) == 8
