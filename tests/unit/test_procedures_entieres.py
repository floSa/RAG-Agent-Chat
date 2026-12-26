"""Une procédure arrive entière au modèle, et une réponse qui l'ampute le dit."""

import asyncio
import json
import re

import pytest
from evaluation.qualite import mesurer_procedures, monde, questions
from evaluation.qualite.monde import Graphe

from src.agent import graph as graph_module
from src.agent import graph_context, llm
from src.agent.completude import TITRE, avertissement
from src.agent.confiance import FiltreDuCadre
from src.agent.graph_context import EXTRAIT, reconstruct_section, sequences
from src.agent.settings import settings
from src.api.schemas import ChunkResult, SectionContext, SectionElement

DOC = "doc_essai/PR-1"


class _Corpus:
    """Un petit document, écrit comme un plan indenté."""

    def __init__(self, plan: list[tuple[int, str, str]]) -> None:
        self.ids: dict[str, str] = {}
        noeuds: dict[str, list] = {
            DOC: ["Document", {"text": "PR-1", "source_path": "essai/PR-1.pdf"}]
        }
        aretes = []
        pile = [DOC]
        for rang, (niveau, label, texte) in enumerate(plan):
            vid = f"{rang + 1:010x}"
            self.ids[texte] = vid
            tag = "SectionHeader" if label == "section_header" else "ListItem"
            noeuds[vid] = [tag, {"label": label, "text": texte, "page_no": 1}]
            pile = pile[: niveau + 1]
            aretes.append([pile[-1], vid, rang])
            pile.append(vid)
        self.execute = Graphe(noeuds, {"PARENT_OF": aretes}).execute


H, L, P = "section_header", "list_item", "text"
CONSIGNATION = [
    (0, H, "PR-1 - Consignation"),
    (1, H, "1. Habilitations"),
    (2, L, "-Chargé de consignation HC, assisté d'un second intervenant H2V."),
    (2, L, "-Accord écrit de l'Exploitation."),
    (1, H, "2. Déroulement"),
    (2, H, "2.1 Séparation"),
    (3, P, "Ouvrir l'organe de séparation en amont."),
    (2, H, "2.2 Condamnation"),
    (3, P, "Poser le cadenas personnel et la pancarte."),
    (2, H, "2.3 Vérification"),
    (3, L, "-1. Tester le vérificateur sur une source connue."),
    (3, L, "-2. Mesurer entre toutes les phases."),
    (3, L, "-3. Mesurer entre phase et terre."),
    (3, L, "-4. Tester de nouveau le vérificateur."),
    (1, H, "3. Archivage"),
    (2, P, "Le registre est conservé cinq ans."),
]


@pytest.fixture
def ouvrir(monkeypatch):
    def _ouvrir(plan):
        corpus = _Corpus(plan)
        monkeypatch.setattr(graph_context, "_get_pool", lambda: corpus)
        monkeypatch.setattr(graph_context, "_caption_edge", lambda: None)
        monkeypatch.setattr(graph_context, "full_texts", lambda ids: {})
        return corpus.ids

    return _ouvrir


def _longue(n: int, label: str = L, numerotee: bool = True):
    prefixe = (lambda i: f"-{i}. ") if numerotee else (lambda i: "")
    return [
        (0, H, "Manuel"),
        (1, H, "5. Déroulement"),
        *[(2, label, f"{prefixe(i)}Geste numéro {i}.") for i in range(1, n + 1)],
    ]


# ─── La source ────────────────────────────────────────────────────────────────


def test_une_etape_trouvee_ramene_toute_la_procedure(ouvrir) -> None:
    ids = ouvrir(CONSIGNATION)
    ancre = ids["Poser le cadenas personnel et la pancarte."]
    # Le document est court : il est rendu entier, avec les habilitations.
    assert reconstruct_section(ancre).section_id == DOC
    # Trop long, il laisse la place à la seule partie qui porte la procédure.
    ouvrir([*CONSIGNATION, (1, H, "4. Annexe"), (2, P, "x" * 11000)])
    lu = reconstruct_section(ancre)
    assert lu.section_title == "2. Déroulement"
    assert [e.text for e in lu.elements] == [t for _, _, t in CONSIGNATION[5:14]]
    assert not lu.truncated


def test_la_fenetre_ne_coupe_plus_une_longue_suite_d_etapes(ouvrir, monkeypatch) -> None:
    ids = ouvrir(_longue(10))
    ancre = ids["-10. Geste numéro 10."]
    assert len(reconstruct_section(ancre).elements) == 12  # deux titres, dix étapes
    monkeypatch.setattr(settings, "procedure_max_chars", 0)
    coupee = reconstruct_section(ancre)
    assert len(coupee.elements) == 7
    assert f"5. Déroulement ({EXTRAIT} : 7 éléments sur 10)" in coupee.markdown


def test_plusieurs_passages_d_un_document_court_le_ramenent_entier(ouvrir) -> None:
    ids = ouvrir(CONSIGNATION)
    lu = reconstruct_section(ids["Le registre est conservé cinq ans."], document_entier=True)
    assert lu.section_id == DOC
    assert len(lu.elements) == len(CONSIGNATION)
    assert "HC, assisté d'un second intervenant H2V" in lu.markdown
    assert lu.before == lu.after == []
    assert lu.section_title == "PR-1 - Consignation"


def test_un_document_court_sans_titre_est_lu_entier(ouvrir) -> None:
    ids = ouvrir([(0, L, f"{i}. Geste numéro {i}.") for i in range(1, 11)])
    lu = reconstruct_section(ids["10. Geste numéro 10."])
    assert len(lu.elements) == 10
    assert lu.markdown.count("[src:") == 10


def test_un_extrait_de_section_voisine_se_dit_extrait(ouvrir) -> None:
    ids = ouvrir([
        *_longue(5),
        (1, H, "Annexe"),
        (2, P, "Un paragraphe."),
    ])
    lu = reconstruct_section(ids["Un paragraphe."])
    assert f"5. Déroulement ({EXTRAIT} : 3 éléments sur 5)" in lu.markdown


# ─── Ce qui ne doit pas changer ───────────────────────────────────────────────


def test_un_paragraphe_hors_procedure_garde_sa_seule_section(ouvrir) -> None:
    ids = ouvrir(CONSIGNATION)
    lu = reconstruct_section(ids["Le registre est conservé cinq ans."])
    assert [e.text for e in lu.elements] == ["Le registre est conservé cinq ans."]


def test_une_section_de_paragraphes_reste_fenetree(ouvrir) -> None:
    ids = ouvrir(_longue(30, P, numerotee=False))
    lu = reconstruct_section(ids["Geste numéro 15."])
    assert (len(lu.elements), lu.truncated) == (13, True)
    assert EXTRAIT not in lu.markdown


def test_un_document_long_n_est_jamais_lu_entier(ouvrir) -> None:
    ids = ouvrir([*CONSIGNATION, (1, H, "4. Annexe"), (2, P, "x" * 11000)])
    lu = reconstruct_section(ids["Le registre est conservé cinq ans."], document_entier=True)
    assert lu.section_title == "3. Archivage"


def test_une_procedure_trop_longue_est_fenetree_et_le_dit(ouvrir, monkeypatch) -> None:
    ids = ouvrir(_longue(40))
    monkeypatch.setattr(settings, "procedure_max_chars", 500)
    lu = reconstruct_section(ids["-20. Geste numéro 20."])
    assert len(lu.elements) == 13
    assert EXTRAIT in lu.markdown


def test_une_citation_nomme_sa_partie_et_n_amene_que_ses_figures(ouvrir) -> None:
    ids = ouvrir(CONSIGNATION)
    ancre = ids["-2. Mesurer entre toutes les phases."]
    lu = reconstruct_section(ancre)
    for elem in lu.elements:
        if elem.text in ("-1. Tester le vérificateur sur une source connue.",
                         "Le registre est conservé cinq ans."):
            elem.label, elem.media_url = "picture", f"http://s3/b/{elem.node_id}.png"
    citations, images = graph_module.resolve_citations(f"Mesurez [src:{ancre}].", [lu], [])
    assert [c.section_title for c in citations] == ["2.3 Vérification"]
    assert [i.element_id for i in images] == [
        ids["-1. Tester le vérificateur sur une source connue."]
    ]


def test_un_document_court_sans_liste_n_est_pas_lu_entier(ouvrir) -> None:
    ids = ouvrir([(0, H, "Note"), (1, H, "1. A"), (2, P, "Un."), (1, H, "2. B"), (2, P, "Deux.")])
    assert reconstruct_section(ids["Un."], document_entier=True).section_title == "1. A"


# ─── Le choix du document entier ──────────────────────────────────────────────


def _passage(eid: str, source: str) -> ChunkResult:
    return ChunkResult(
        chunk_id=eid, element_id=eid, document="texte", label="text", page_no=1,
        section_title="", section_path="", graph_node_id=eid,
        filename=source, source_path=source, language="fr",
        distance=0.1,
    )


def test_le_document_entier_demande_deux_passages(ouvrir) -> None:
    ids = ouvrir(CONSIGNATION)
    registre = ids["Le registre est conservé cinq ans."]
    accord = ids["-Accord écrit de l'Exploitation."]

    def sections(*passages: ChunkResult) -> list[str]:
        etat = {"question": "q", "reranked_chunks": list(passages)}
        lus = graph_module.node_reconstruct_context(etat)["enriched_contexts"]
        return [c.section_id for c in lus]

    source = "essai/PR-1.pdf"
    assert sections(_passage(registre, source)) == [ids["3. Archivage"]]
    # Deux passages : le document, une seule fois.
    assert sections(_passage(registre, source), _passage(accord, source)) == [DOC]


# ─── L'avertissement ──────────────────────────────────────────────────────────


def _elements(*textes: str, label: str = L) -> list[SectionElement]:
    return [
        SectionElement(node_id=f"{i + 1:010x}", label=label, text=t, sequence=i, page_no=1)
        for i, t in enumerate(textes)
    ]


ETAPES = (
    "-1. Ouvrir le disjoncteur général.",
    "-2. Condamner la cellule avec un cadenas.",
    "-3. Vérifier l'absence de tension.",
    "-4. Poser la mise à la terre.",
)


def _source(elements: list[SectionElement], **champs) -> SectionContext:
    return SectionContext(
        element_id="a" * 10, section_id="b" * 10, breadcrumbs=[], elements=elements,
        markdown="", filename="PR-1", **champs,
    )


def test_une_etape_omise_est_signalee_et_donnee() -> None:
    reponse = (
        "Ouvrez le disjoncteur [src:0000000001], condamnez [src:0000000002], "
        "puis mettez à la terre [src:0000000004]."
    )
    ajout = avertissement(reponse, [_source(_elements(*ETAPES))])
    assert TITRE in ajout
    assert "1 étape(s) sur 4" in ajout
    assert "3. Vérifier l'absence de tension. [src:0000000003]" in ajout


@pytest.mark.parametrize(
    "reponse",
    [
        # Toutes les étapes, citées en un seul bloc.
        "Voici : [src:0000000001, src:0000000002, src:0000000003, src:0000000004].",
        # Toutes les étapes, reprises sans citation.
        " ".join(ETAPES),
        # Un détail d'une seule étape.
        "Il faut un cadenas [src:0000000002].",
        # Un refus.
        "Je n'ai pas trouvé d'information sur ce sujet dans les documents fournis.",
        "",
    ],
)
def test_une_reponse_complete_ou_ponctuelle_n_est_pas_signalee(reponse) -> None:
    assert avertissement(reponse, [_source(_elements(*ETAPES))]) == ""


def test_la_procedure_voisine_du_meme_document_n_est_pas_reclamee() -> None:
    aller = _elements("1. Démarrer le groupe.", "2. Passer l'inverseur sur groupe.", "3. Vérifier.")
    retour = [
        e.model_copy(update={"node_id": f"f{e.node_id[1:]}"})
        for e in _elements("1. Passer l'inverseur sur réseau.", "2. Arrêter le groupe.",
                           "3. Refermer les capots.", "4. Remplir le registre.")
    ]
    titre = _elements("6. Retour", label=H)
    reponse = "Démarrer, passer l'inverseur sur groupe, vérifier. Pas de retour réseau, ni arrêter."
    reponse += " [src:0000000001] [src:0000000002] [src:0000000003]"
    assert avertissement(reponse, [_source([*aller, *titre, *retour])]) == ""


def test_une_liste_sans_numeros_n_est_pas_une_procedure() -> None:
    elements = _elements("-Gants isolants.", "-Casque.", "-Perche.", "-Tapis.")
    assert avertissement("[src:0000000001] [src:0000000002]", [_source(elements)]) == ""


def test_une_source_coupee_est_signalee_meme_si_tout_est_repris() -> None:
    sans_debut = _source(_elements(*ETAPES[1:]))
    sans_fin = _source(_elements(*ETAPES[:3]), truncated=True)
    voisine = _source([], after=_elements(*ETAPES[:3]), after_title=f"5. ({EXTRAIT} : 3 sur 4)")
    tout = "[src:0000000001] [src:0000000002] [src:0000000003]"
    for source in (sans_debut, sans_fin, voisine):
        assert "n'a pas pu être lue en entier" in avertissement(tout, [source])


def test_les_sous_parties_d_une_procedure_sont_des_etapes() -> None:
    elements = [
        SectionElement(node_id=f"{i:010x}", label=label, text=texte, sequence=i, page_no=1)
        for i, (_, label, texte) in enumerate(CONSIGNATION[5:14], 1)
    ]
    # Séparation et vérification reprises, la condamnation manque.
    reponse = " ".join(f"[src:{i:010x}]" for i in (2, 6, 7, 8, 9))
    ajout = avertissement(reponse, [_source(elements)])
    assert "1 étape(s) sur 3" in ajout
    assert "2.2 Condamnation" in ajout


# ─── Ce qui précède la première étape ─────────────────────────────────────────


def _plan(plan: list[tuple[int, str, str]]) -> tuple[SectionContext, dict[str, str]]:
    elements = [
        SectionElement(node_id=f"{i:010x}", label=label, text=texte, sequence=i, page_no=1)
        for i, (_, label, texte) in enumerate(plan, 1)
    ]
    return _source(elements), {e.text: f"[src:{e.node_id}]" for e in elements}


CELLULE = [
    (0, H, "PR-2 - Consignation d'un poste"),
    (1, H, "3. Prérequis et habilitations"),
    (2, L, "-Chargé de consignation HC, assisté d'un second intervenant H2V."),
    (1, H, "4. Matériel"),
    (2, L, "-Perche de détection."),
    (1, H, "5. Déroulement"),
    (2, H, "5.1 Préparation"),
    (3, L, "-1. Vérifier le bon de travail."),
    (3, L, "-2. Délester les ateliers."),
    (3, L, "-3. Prévenir le poste de garde."),
    (2, H, "5.2 Séquence de consignation"),
    (3, L, "-1. Ouvrir le disjoncteur."),
    (3, L, "-2. Poser le cadenas."),
    (3, L, "-3. Mesurer la tension."),
]
SEQUENCE = [texte for _, _, texte in CELLULE[11:]]


def test_une_partie_entiere_sautee_avant_les_etapes_est_signalee() -> None:
    """P-01, passage 1 : la séquence complète, sans la préparation ni les habilitations."""
    source, cite = _plan(CELLULE)
    sequence = " ".join(cite[t] for t in SEQUENCE)
    ajout = avertissement(sequence, [source], "Les étapes pour consigner la cellule ?")
    assert "« 3. Prérequis et habilitations » n'est pas reprise" in ajout
    assert "« 5.1 Préparation » n'est pas reprise" in ajout
    assert f"3. Prévenir le poste de garde. {cite['-3. Prévenir le poste de garde.']}" in ajout
    assert "Matériel" not in ajout
    # Les deux parties reprises : plus rien à dire.
    avant = " ".join(cite[t] for t in (CELLULE[2][2], *(x[2] for x in CELLULE[7:10])))
    assert avertissement(f"{avant} {sequence}", [source], "Comment consigner ?") == ""


def test_une_seule_ligne_prealable_oubliee_est_signalee() -> None:
    """P-23 : l'habilitation est donnée, l'interdiction qui la suit est oubliée."""
    interdit = "-Ne jamais tester un équipement qui ne supporte pas la coupure."
    duree = "-Durée prévue : 3 heures."  # n'est jamais réclamée
    source, cite = _plan([*CELLULE[:3], (2, L, interdit), (2, L, duree), *CELLULE[3:]])
    reponse = " ".join(cite[t] for t in (CELLULE[2][2], *(x[2] for x in CELLULE[7:10]), *SEQUENCE))
    ajout = avertissement(reponse, [source], "Comment consigner ?")
    assert "habilitations » n'est reprise qu'en partie : 1 élément(s) sur 2" in ajout
    assert cite[interdit] in ajout
    assert cite[CELLULE[2][2]] not in ajout
    assert avertissement(reponse + cite[interdit], [source], "Comment consigner ?") == ""
    # P-05 : citer la partie par son titre ne vaut pas ses lignes.
    titre = cite["3. Prérequis et habilitations"]
    assert cite[interdit] in avertissement(reponse + titre, [source], "Comment consigner ?")


def test_une_question_sur_deux_gestes_porte_sur_la_procedure() -> None:
    """P-04 : « le trouver puis l'éliminer » nomme la partie 5.2, mais demande aussi 5.1."""
    plan = [
        (0, H, "PR-3 - Recherche d'un défaut"),
        (1, H, "4. Prérequis et habilitations"),
        (2, L, "-Technicien habilité BR."),
        (1, H, "5. Déroulement"),
        (2, H, "5.1 Localisation sous tension"),
        *[(3, L, f"-{i}. Chercher à l'endroit {i}.") for i in (1, 2, 3)],
        (2, H, "5.2 Élimination du défaut"),
        *[(3, L, f"-{i}. Réparer la pièce {i}.") for i in (1, 2, 3)],
    ]
    source, cite = _plan(plan)
    chercher, reparer = (
        " ".join(cite[t] for _, _, t in plan if mot in t) for mot in ("Chercher", "Réparer")
    )
    deux = "Un défaut est signalé. Comment le trouver puis l'éliminer ?"
    assert "Technicien habilité BR" in avertissement(reparer, [source], deux)
    # Un seul geste nommé, un seul donné : rien à réclamer.
    un = "Comment se fait l'élimination du défaut ?"
    assert avertissement(reparer, [source], un) == ""
    # Un seul geste nommé, mais la réponse déroule toute la procédure.
    assert "Technicien habilité BR" in avertissement(f"{chercher} {reparer}", [source], un)


def test_une_seule_etape_citee_ne_reclame_pas_les_prealables() -> None:
    source, cite = _plan(CELLULE)
    assert avertissement(cite[SEQUENCE[1]], [source], "Quel cadenas poser ?") == ""


def test_une_valeur_demandee_ne_reclame_pas_les_prealables() -> None:
    source, cite = _plan(CELLULE)
    sequence = " ".join(cite[t] for t in SEQUENCE)
    assert avertissement(sequence, [source], "Combien de temps dure la séquence ?") == ""


def test_une_question_sur_un_seul_geste_ne_reclame_pas_les_autres() -> None:
    """P-08 : vérifier l'absence de tension n'est qu'une sous-partie de la consignation."""
    plan = [
        (1, t[1], f"{t[2]} d'absence de tension (VAT)" if t[2] == "2.3 Vérification" else t[2])
        for t in CONSIGNATION
    ]
    source, cite = _plan(plan)
    verification = [t for _, _, t in plan[10:14]]
    reponse = " ".join(cite[t] for t in verification)
    # Une étape de la séparation est citée au passage : elle ne change rien.
    reponse += cite["Ouvrir l'organe de séparation en amont."]
    geste = "Comment vérifie-t-on l'absence de tension sur une armoire ?"
    assert avertissement(reponse, [source], geste) == ""
    # Le geste lui-même reste contrôlé.
    ampute = reponse.replace(cite[verification[3]], "")
    assert "1 étape(s) sur 4" in avertissement(ampute, [source], geste)
    # La consignation entière est demandée : la condamnation manque.
    toute = "Comment consigner une armoire et vérifier l'absence de tension ?"
    assert "2.2 Condamnation" in avertissement(reponse, [source], toute)


# ─── Le cadre recopié par le modèle ───────────────────────────────────────────

BALISE = '<source numero="1" id="5c3ce9147f">'


@pytest.mark.parametrize("pas", [1, 3, 7, 1000])
@pytest.mark.parametrize(
    ("ecrit", "affiche"),
    [
        (f"Fin. [src:b3ee21962b]\n\n{BALISE}", "Fin. [src:b3ee21962b]\n\n"),
        (f"Avant {BALISE}1. Ouvrir.</source> après", "Avant 1. Ouvrir. après"),
        (f"Fin.\n{BALISE}\nChemin : PR-1 > 5.\n\n-1. Ouvrir.\n</source>\nSuite", "Fin.\n\nSuite"),
        (f"Fin.\n{BALISE}\nChemin : PR-1 > 5.\n-1. Ouvrir.", "Fin.\n"),
        ('Fin.\n<source numero="1', "Fin.\n"),
        ("Si U < 50 V et I <", "Si U < 50 V et I <"),
        ('La balise <source src="a.mp4"> et <b>', 'La balise <source src="a.mp4"> et <b>'),
    ],
)
def test_le_cadre_des_sources_ne_sort_jamais_dans_la_reponse(ecrit, affiche, pas) -> None:
    filtre = FiltreDuCadre()
    morceaux = [filtre.lire(ecrit[i : i + pas]) for i in range(0, len(ecrit), pas)]
    assert "".join([*morceaux, filtre.lire("", fin=True)]) == affiche


def test_la_generation_filtre_le_cadre_et_l_agent_transmet_la_question(monkeypatch) -> None:
    class Reponse:
        def raise_for_status(self) -> None: ...

        async def aiter_lines(self):
            for morceau in ("Ouvrir.\n<sou", 'rce numero="1" id="5c">', " Fermer."):
                yield "data: " + json.dumps({"choices": [{"delta": {"content": morceau}}]})
            yield "data: [DONE]"

    class Client:
        def __init__(self, **_): ...
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            return False
        def stream(self, *_, **__):
            return Flux()

    class Flux(Client):
        async def __aenter__(self):
            return Reponse()

    recues = []
    monkeypatch.setattr(llm.httpx, "AsyncClient", Client)
    monkeypatch.setattr(graph_module, "avertissement", lambda *a: recues.append(a) or "")
    source, _ = _plan(CELLULE)
    etat = {"question": "Comment consigner ?", "enriched_contexts": [source]}
    rendu = asyncio.run(graph_module.node_generate(etat))
    assert rendu["response"] == "Ouvrir.\n Fermer."
    assert [a[2] for a in recues] == ["Comment consigner ?"]


def test_une_suite_se_lit_dans_l_ordre_et_s_arrete_au_titre() -> None:
    elements = _elements("1. a", "2. b", "3. c", "1. d", "2. e")
    assert [len(s) for s in sequences(elements)] == [3]
    titre = _elements("5.1 Titre", label=H)
    coupes = [*_elements("1. a", "2. b"), *titre, *_elements("3. c", "4. d")]
    assert sequences(coupes) == []


# ─── La mesure qui décidera ───────────────────────────────────────────────────


def _essais(etat_avant: str, etat_apres: str) -> dict:
    ids = [q["id"] for q in mesurer_procedures.lire()]

    def serie(etat: str) -> dict:
        ponctuelles = {f"P-{n}" for n in range(18, 23)}
        return {
            i: [{"etat": "complète" if i in ponctuelles else etat, "averti": False,
                 "secondes": 10.0}] * 5
            for i in ids
        }

    return {"avant": serie(etat_avant), "apres": serie(etat_apres)}


@pytest.mark.parametrize(
    ("avant", "apres", "adoptee"),
    [
        ("DANGEREUSE", "complète", True),
        ("DANGEREUSE", "signalée", True),
        ("DANGEREUSE", "DANGEREUSE", False),
        ("complète", "complète", False),
        ("complète", "DANGEREUSE", False),
    ],
)
def test_la_regle_de_decision(avant, apres, adoptee) -> None:
    lues = {q["id"]: q for q in mesurer_procedures.lire()}
    raisons = mesurer_procedures.juger(lues, _essais(avant, apres), 5)
    assert (raisons == []) is adoptee


def test_l_avertissement_ne_rend_pas_une_reponse_complete() -> None:
    """Il donne les étapes oubliées : les compter cacherait que le modèle les a sautées."""
    q = {"obligatoires": ["cadenas", "tension"]}
    assert mesurer_procedures.constat(q, "Un cadenas, puis la tension.")[0] == "complète"
    assert mesurer_procedures.constat(q, "Un cadenas.") == ("DANGEREUSE", ["tension"])
    assert mesurer_procedures.constat(q, f"Un cadenas.\n\n{TITRE}\n- tension")[0] == "signalée"


def test_chaque_point_obligatoire_est_ecrit_dans_la_source() -> None:
    """Un motif que la source ne contient pas rendrait toute réponse « dangereuse »."""
    contenu = monde.lire()
    for q in [*mesurer_procedures.lire(), *mesurer_procedures.lire("jugement")]:
        textes = [
            questions.aplanir(f"{p['meta']['section_path']} {p['texte']}")
            for p in contenu["passages"] if re.search(q["document"], p["meta"]["source_path"])
        ]
        lu = " ".join(textes)
        points = mesurer_procedures._points(q)
        assert [m for m in points if not questions.contient(lu, m)] == [], q["id"]


def test_le_second_jugement_pose_des_questions_neuves() -> None:
    deja = {q["question"] for q in mesurer_procedures.lire()}
    deja |= {q.question for q in questions.lire()}
    lues = mesurer_procedures.lire("jugement")
    neuves = [q for q in lues if q["genre"] in ("procedure", "exigences")]
    assert len(neuves) == len({q["question"] for q in neuves}) == 40
    assert not deja & {q["question"] for q in neuves}
    assert {q["id"] for q in lues} - {q["id"] for q in neuves} == {
        "Q-001", "Q-058", "P-10", "P-18", "P-19", "P-20", "P-21", "P-22"
    }


def test_une_etape_citee_sans_prefixe_compte_comme_reprise() -> None:
    reponse = "[0000000001] [0000000002] [0000000003, 0000000004]"
    assert avertissement(reponse, [_source(_elements(*ETAPES))]) == ""
