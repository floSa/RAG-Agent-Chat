"""La réponse donne-t-elle toute la procédure ? Sinon, elle le dit.

Une procédure de sécurité tronquée qui a l'air complète est la pire erreur du chat. Le
modèle peut sauter une étape qu'il avait sous les yeux : aucune consigne ne le garantit.
Ici, du code compare les étapes reprises à celles de la source, et ajoute ce qui manque.
"""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from src.agent.confiance import neutraliser
from src.agent.graph_context import EXTRAIT, est_un_titre, sequences
from src.api.schemas import SectionContext, SectionElement

# Repère stable de l'avertissement, pour le reconnaître dans une réponse.
TITRE = "**Attention, procédure incomplète.**"

# Une étape est reprise si elle est citée, ou si la réponse contient cette part de ses mots.
_PART_DES_MOTS = 0.6
# Une seule étape reprise : la question portait sur un détail, pas sur la procédure.
_ETAPES_REPRISES_MIN = 2
_APERCU = 160
# « Combien de temps… », « à quel couple… » : une valeur est demandée, pas une manœuvre.
_UNE_VALEUR = re.compile(
    r"\bcombien\b|\bquel(?:le)?s? (?:couple|courant|delai|distance|duree|frequence|intervalle|"
    r"periodicite|pression|puissance|resistance|section|seuil|temperature|temps|tension|valeur)"
)
# Une durée annoncée n'est pas une condition : l'omettre ne rend rien incomplet.
_DUREE = re.compile(r"\W*duree (?:prevue|indicative|estimee)")
# « Le trouver puis l'éliminer » : plusieurs gestes sont demandés, pas un seul.
_PLUSIEURS_GESTES = re.compile(r"\b(?:puis|ensuite|et)\b")
# Au-delà, une partie sautée n'est plus recopiée en entier dans l'avertissement.
_ELEMENTS_CITES_MAX = 8

_SOUS_TITRE = re.compile(r"\s*(\d+(?:\.\d+)*)\.(\d+)[.)]?\s")
_NUMERO = re.compile(r"\s*(\d+(?:\.\d+)*)[.)]?\s")
# Les titres de ce qui se fait ou se vérifie AVANT la première étape.
_PREALABLE = re.compile(
    r"\b(?:prerequis|pre-requis|habilitation|prepar|prealable|condition|precaution)"
)
_IDENTIFIANT = re.compile(r"[a-f0-9]{10}")
# Le préfixe manque parfois : même tolérance que `graph._BLOC_REPONSE`.
_CITATION = re.compile(r"\[\s*(?:src:[^\]]*|[a-f0-9]{10}(?:\s*,\s*[a-f0-9]{10})*\s*)\]", re.I)


@dataclass(frozen=True)
class _Etape:
    element: SectionElement
    # Ce qui, cité, vaut l'étape : elle-même, et le contenu de la sous-partie.
    identifiants: frozenset[str]


def _plat(texte: str) -> str:
    plat = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in plat if not unicodedata.combining(c))


def _mots(texte: str) -> set[str]:
    return {m for m in re.findall(r"[a-z0-9]+", _plat(texte)) if len(m) >= 4}


def _sous_parties(elements: Sequence[SectionElement]) -> list[list[_Etape]]:
    """Les suites de sous-titres « 5.1 », « 5.2 », « 5.3 » : trois au moins."""
    suites: list[list[_Etape]] = []
    attendu: tuple[str, int] | None = None
    for i, elem in enumerate(elements):
        titre = _SOUS_TITRE.match(elem.text) if est_un_titre(elem.label) else None
        if titre is None:
            continue
        contenu = [elem.node_id]
        for suivant in elements[i + 1 :]:
            if est_un_titre(suivant.label):
                break
            contenu.append(suivant.node_id)
        etape = _Etape(elem, frozenset(contenu))
        if attendu == (titre[1], int(titre[2])):
            suites[-1].append(etape)
        else:
            suites.append([etape])
        attendu = (titre[1], int(titre[2]) + 1)
    return [s for s in suites if len(s) >= 3]


def _suites(ctx: SectionContext) -> list[tuple[list[_Etape], bool]]:
    """(étapes, la source est-elle elle-même coupée) pour tout ce que porte une section."""
    trouvees = [(s, False) for s in _sous_parties(ctx.elements)]
    for elements, coupee in (
        (ctx.elements, ctx.truncated),
        (ctx.before, EXTRAIT in ctx.before_title),
        (ctx.after, EXTRAIT in ctx.after_title),
    ):
        for suite in sequences(elements):
            etapes = [_Etape(e, frozenset({e.node_id})) for e in suite]
            # Coupée si la suite touche le bord coupé, ou ne commence pas à 1.
            au_bord = coupee and suite[-1] is elements[-1]
            sans_debut = re.match(r"\D*0*1\D", suite[0].text) is None
            trouvees.append((etapes, au_bord or sans_debut))
    return trouvees


def _partie(elements: Sequence[SectionElement], rang: int) -> list[SectionElement]:
    """Ce que porte le titre placé à `rang`, sous-titres numérotés compris."""
    numero = _NUMERO.match(elements[rang].text)
    contenu = []
    for elem in elements[rang + 1 :]:
        if est_un_titre(elem.label):
            dessous = _NUMERO.match(elem.text)
            if not (numero and dessous and dessous[1].startswith(f"{numero[1]}.")):
                break
        contenu.append(elem)
    return contenu


def _racines(texte: str) -> list[str]:
    """Les mots utiles, réduits à leur début : « vérification » et « vérifie » se valent."""
    return [m[:5] for m in re.findall(r"[a-z]+", _plat(texte)) if len(m) >= 4]


def _sous_partie_demandee(question: str, ctx: SectionContext) -> list[SectionElement] | None:
    """La sous-partie (« 5.3 ») que la question nomme, si elle ne demande qu'elle.

    « Comment vérifier l'absence de tension ? » porte sur un geste de la consignation :
    réclamer les autres serait une fausse alerte. Dès que la question nomme aussi l'acte
    du document (le premier mot de son titre), ou enchaîne deux gestes, elle porte sur
    la procédure entière.
    """
    if _PLUSIEURS_GESTES.search(_plat(question)):
        return None
    posee = set(_racines(question))
    titres = [i for i, e in enumerate(ctx.elements) if est_un_titre(e.label)]
    if not posee or not titres:
        return None
    acte = _racines(ctx.elements[titres[0]].text)[:1]
    if not acte or acte[0] in posee:
        return None
    for i in titres:
        titre = ctx.elements[i].text
        nom = _racines(re.sub(r"\([^)]*\)", " ", titre))
        if _SOUS_TITRE.match(titre) and nom and posee.issuperset(nom):
            return [ctx.elements[i], *_partie(ctx.elements, i)]
    return None


def _prealables(
    ctx: SectionContext, etapes: list[_Etape]
) -> list[tuple[SectionElement, list[SectionElement]]]:
    """Les parties à lire avant ces étapes : habilitations, préparation, conditions."""
    rangs = {e.node_id: i for i, e in enumerate(ctx.elements)}
    debut = rangs.get(etapes[0].element.node_id, 0)
    parties = []
    for i, elem in enumerate(ctx.elements[:debut]):
        if not (est_un_titre(elem.label) and _NUMERO.match(elem.text)):
            continue
        contenu = [
            e for e in _partie(ctx.elements, i)
            if e.text.strip() and not _DUREE.match(_plat(e.text))
        ]
        # Une partie qui contient les étapes n'est pas à lire avant elles.
        if contenu and _PREALABLE.search(_plat(elem.text)) and rangs[contenu[-1].node_id] < debut:
            parties.append((elem, contenu))
    return parties


def avertissement(
    reponse: str, soumises: Sequence[SectionContext], question: str = ""
) -> str:
    """Le texte à ajouter à la réponse. Vide si elle est complète ou ponctuelle."""
    cites = {i for bloc in _CITATION.findall(reponse) for i in _IDENTIFIANT.findall(bloc)}
    mots = _mots(_CITATION.sub(" ", reponse))

    def reprise(etape: _Etape) -> bool:
        attendus = _mots(etape.element.text)
        return bool(etape.identifiants & cites) or (
            bool(attendus) and len(attendus & mots) >= _PART_DES_MOTS * len(attendus)
        )

    prealables_dus = not _UNE_VALEUR.search(_plat(question))
    demandees = {
        ctx.section_id: {e.node_id for e in lue}
        for ctx in soumises if (lue := _sous_partie_demandee(question, ctx)) is not None
    }
    # Une réponse qui déroule aussi une autre suite ne s'est pas limitée au geste nommé.
    for ctx in soumises:
        geste = demandees.get(ctx.section_id, set())
        if geste and any(
            2 * sum(map(reprise, s)) > len(s)
            for s, _ in _suites(ctx) if not any(e.element.node_id in geste for e in s)
        ):
            del demandees[ctx.section_id]
    suites = [
        (s, coupee, ctx) for ctx in soumises for s, coupee in _suites(ctx)
        if ctx.section_id not in demandees
        or all(e.element.node_id in demandees[ctx.section_id] for e in s)
    ]
    # Une suite lue entière dans une source l'emporte sur son extrait dans une autre.
    suites.sort(key=lambda s: (s[1], -len(s[0])))
    vues: set[str] = set()
    alertes: list[str] = []
    for etapes, coupee, ctx in suites:
        ids = {e.element.node_id for e in etapes}
        if ids & vues:
            continue
        vues |= ids
        manquent = [e for e in etapes if not reprise(e)]
        reprises = len(etapes) - len(manquent)
        source = neutraliser(ctx.filename) or "source"
        # La réponse déroule la procédure : ce qui la précède compte aussi.
        if reprises > len(manquent) and prealables_dus and ctx.section_id not in demandees:
            for titre, contenu in _prealables(ctx, etapes):
                # Citer le titre ne vaut pas la partie : chaque ligne se cherche.
                if titre.node_id in vues:
                    continue
                vues |= {titre.node_id, *(e.node_id for e in contenu)}
                oublies = [e for e in contenu if not reprise(_Etape(e, frozenset({e.node_id})))]
                if oublies:
                    alertes += _prealable_oublie(source, titre, oublies, len(contenu))
        if reprises < _ETAPES_REPRISES_MIN or not (manquent or coupee):
            continue
        # Aucune étape citée : quelques mots communs ne suffisent pas, c'est peut-être une
        # autre procédure du même document (basculer sur le groupe, puis en revenir).
        if not any(e.identifiants & cites for e in etapes) and 2 * reprises <= len(etapes):
            continue
        if manquent:
            alertes.append(
                f"{source} : {len(manquent)} étape(s) sur {len(etapes)} ne sont pas "
                "reprises ci-dessus."
            )
            alertes += [
                f"- {_apercu(e.element.text)} [src:{e.element.node_id}]" for e in manquent
            ]
        if coupee:
            alertes.append(f"{source} : la liste d'étapes n'a pas pu être lue en entier.")
    if not alertes:
        return ""
    return "\n\n" + "\n".join([TITRE, "", *alertes, "", "Lire la source entière avant d'agir."])


def _prealable_oublie(
    source: str, titre: SectionElement, contenu: list[SectionElement], total: int
) -> list[str]:
    manque = (
        "n'est pas reprise ci-dessus." if len(contenu) == total
        else f"n'est reprise qu'en partie : {len(contenu)} élément(s) sur {total} manquent."
    )
    lignes = [f"{source} : la partie « {_apercu(titre.text)} » {manque}"]
    lignes += [
        f"- {_apercu(e.text)} [src:{e.node_id}]" for e in contenu[:_ELEMENTS_CITES_MAX]
    ]
    if (reste := len(contenu) - _ELEMENTS_CITES_MAX) > 0:
        lignes.append(f"- et {reste} autre(s) élément(s), à lire dans la source.")
    return lignes


def _apercu(texte: str) -> str:
    propre = neutraliser(" ".join(texte.split())).lstrip("-• ")
    return propre if len(propre) <= _APERCU else propre[:_APERCU].rsplit(" ", 1)[0] + "…"
