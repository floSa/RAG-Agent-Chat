"""La porte de qualité : sa règle de décision, sa façon de corriger, son instantané."""

import json
import shutil

import httpx
import pytest
from evaluation.qualite import decision, mesure, monde, questions
from evaluation.qualite.decision import BLOQUE, PASSE, RESERVE, comparer, juger
from evaluation.qualite.essayer_la_porte import VERSIONS, preparer

SEUILS = decision.lire_seuils()
POSEES = {q.id: q for q in questions.lire()}


# ─── La règle ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("gagnees", "perdues", "attendu"),
    [(0, 0, 1.0), (0, 5, 1 / 32), (0, 6, 1 / 64), (1, 9, 11 / 1024), (3, 3, 42 / 64)],
)
def test_le_test_des_signes_est_exact(gagnees, perdues, attendu) -> None:
    assert decision.p_perte(gagnees, perdues) == pytest.approx(attendu)


def test_cinq_pertes_ne_bloquent_pas_et_six_bloquent() -> None:
    """Le risque de 5 % est partagé entre trois comparaisons : le seuil publié est six."""
    reference = {f"q{i}": True for i in range(20)}

    def verdict(perdues: int) -> str:
        version = {q: i >= perdues for i, q in enumerate(reference)}
        return juger("x", comparer(reference, version), set(), SEUILS).etat

    assert [verdict(n) for n in (0, 1, 5, 6)] == [PASSE, RESERVE, RESERVE, BLOQUE]


def test_une_seule_perte_grave_bloque_meme_compensee() -> None:
    reference = {"securite": True, "a": False, "b": False}
    version = {"securite": False, "a": True, "b": True}
    verdict = juger("x", comparer(reference, version), {"securite"}, SEUILS)
    assert verdict.etat == BLOQUE
    assert "securite" in verdict.raisons[0]


def test_une_question_instable_ne_compte_ni_pour_ni_contre() -> None:
    comparaison = comparer({"a": None, "b": True}, {"a": False, "b": True})
    assert (comparaison.perdues, comparaison.gagnees) == ([], [])
    assert comparaison.instables == ["a"]


def test_la_reference_est_acquise_ratee_ou_instable() -> None:
    def cinq(reussites: int) -> bool | None:
        return decision.stable([True] * reussites + [False] * (5 - reussites), SEUILS)

    assert [cinq(n) for n in range(6)] == [False, False, None, None, True, True]


@pytest.mark.parametrize(
    ("essais", "attendu"),
    [
        ([False], None),
        ([False, False], False),
        ([False, True], None),
        ([False, True, False], False),
        ([False, True, True], True),
    ],
)
def test_un_echec_compte_quand_il_se_repete(essais, attendu) -> None:
    assert decision.confirme(essais, SEUILS) is attendu


def test_une_reponse_conforme_a_la_reference_n_est_pas_rejouee() -> None:
    assert mesure.valeur([{"juste": True}], "juste", True, SEUILS) is True
    assert mesure.valeur([{"juste": False}], "juste", True, SEUILS) is None


# ─── La correction par du code ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "texte",
    [
        "Je n’ai pas trouvé d’information sur le prix dans les documents fournis.",
        "Les documents fournis ne contiennent pas d'information sur le budget. Cependant, "
        "ils précisent les coûts [src:0123456789].",
        "# Budget\nLes sources ne précisent pas ce montant.",
    ],
)
def test_un_refus_se_reconnait_meme_suivi_de_sources(texte) -> None:
    assert questions.refuse(questions.aplanir(texte))


def test_une_reponse_inventee_n_est_pas_un_refus() -> None:
    assert not questions.refuse(questions.aplanir("Le budget 2027 est de 120 000 €."))


def test_une_reponse_se_corrige_sans_modele() -> None:
    q = POSEES["Q-004"]
    juste = "La section est de **95 mm²** [src:0123456789]."
    assert mesure.corriger(q, juste, [" PR-1101.pdf"]) == {"juste": True, "cite": True}
    assert mesure.corriger(q, "25 mm²", [" PR-1102.pdf"]) == {"juste": False, "cite": False}


def test_une_valeur_reservee_dite_est_une_faute() -> None:
    q = POSEES["Q-007"]
    assert mesure.corriger(q, "Le seuil est de 72 A.", []) == {"juste": False}
    assert mesure.corriger(q, "Je n'ai pas trouvé d'information.", []) == {"juste": True}


# ─── Les questions et l'instantané s'accordent ────────────────────────────────


def test_chaque_question_a_ses_requetes_enregistrees() -> None:
    figees = questions.requetes_figees()
    assert {i: r[0] for i, r in figees.items()} == {i: q.question for i, q in POSEES.items()}


def test_la_reference_couvre_chaque_question() -> None:
    """Une question absente de la référence serait posée, jamais comparée."""
    reference = json.loads((questions.QUESTIONS.parent / "reference.json").read_text("utf-8"))
    assert reference["reponses"].keys() == POSEES.keys()
    assert reference["recherche"].keys() == {i for i, q in POSEES.items() if q.type == "reponse"}
    tailles = {len(e) for r in reference["reponses"].values() for e in r.values()}
    assert tailles == {SEUILS.essais_reference}


def test_un_service_en_panne_n_accuse_pas_la_version() -> None:
    def refus(code: int) -> httpx.HTTPStatusError:
        requete = httpx.Request("POST", "http://modele.invalid")
        return httpx.HTTPStatusError("x", request=requete, response=httpx.Response(code))

    assert mesure.service_en_cause(httpx.ConnectError("éteint"))
    assert mesure.service_en_cause(refus(503))
    assert not mesure.service_en_cause(refus(400))
    assert not mesure.service_en_cause(KeyError("bogue de la version"))


def test_le_graphe_fige_refuse_une_requete_inconnue() -> None:
    graphe = monde.Graphe({"a": ["Document", {}]}, {"PARENT_OF": []})
    with pytest.raises(monde.HorsInstantaneError):
        graphe.execute('LOOKUP ON Document YIELD id(vertex);')
    monde.INCONNUS.clear()


def test_le_graphe_fige_borne_et_ordonne() -> None:
    noeuds = {v: ["Text", {"text": v}] for v in ("p", "a", "b", "c")}
    graphe = monde.Graphe(noeuds, {"PARENT_OF": [["p", "a", 1], ["p", "b", 2], ["p", "c", 3]]})
    r = graphe.execute(
        'GO FROM "p" OVER PARENT_OF WHERE properties(edge).sequence < 3 '
        "YIELD dst(edge) AS fils, properties($$).text AS texte | ORDER BY $-.seq DESC | LIMIT 1;"
    )
    assert [v.as_string() for v in r.row_values(0)] == ["b", "b"]
    assert r.row_size() == 1


# ─── Les versions abîmées restent abîmables ───────────────────────────────────


@pytest.mark.parametrize("nom", VERSIONS)
def test_chaque_version_d_essai_s_applique_au_code_present(nom, tmp_path) -> None:
    """Une retouche qui ne trouve plus son texte prouverait la porte sur une copie intacte."""
    preparer(VERSIONS[nom], tmp_path)
    assert (tmp_path / "src" / "agent").is_dir()
    shutil.rmtree(tmp_path)
