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

_SOUS_TITRE = re.compile(r"\s*(\d+(?:\.\d+)*)\.(\d+)[.)]?\s")
_IDENTIFIANT = re.compile(r"[a-f0-9]{10}")
_CITATION = re.compile(r"\[\s*src:[^\]]*\]", re.I)


@dataclass(frozen=True)
class _Etape:
    element: SectionElement
    # Ce qui, cité, vaut l'étape : elle-même, et le contenu de la sous-partie.
    identifiants: frozenset[str]


def _mots(texte: str) -> set[str]:
    plat = unicodedata.normalize("NFKD", texte.lower())
    plat = "".join(c for c in plat if not unicodedata.combining(c))
    return {m for m in re.findall(r"[a-z0-9]+", plat) if len(m) >= 4}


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


def avertissement(reponse: str, soumises: Sequence[SectionContext]) -> str:
    """Le texte à ajouter à la réponse. Vide si elle est complète ou ponctuelle."""
    cites = {i for bloc in _CITATION.findall(reponse) for i in _IDENTIFIANT.findall(bloc)}
    mots = _mots(_CITATION.sub(" ", reponse))

    def reprise(etape: _Etape) -> bool:
        attendus = _mots(etape.element.text)
        return bool(etape.identifiants & cites) or (
            bool(attendus) and len(attendus & mots) >= _PART_DES_MOTS * len(attendus)
        )

    suites = [(s, coupee, ctx) for ctx in soumises for s, coupee in _suites(ctx)]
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
        if reprises < _ETAPES_REPRISES_MIN or not (manquent or coupee):
            continue
        # Aucune étape citée : quelques mots communs ne suffisent pas, c'est peut-être une
        # autre procédure du même document (basculer sur le groupe, puis en revenir).
        if not any(e.identifiants & cites for e in etapes) and 2 * reprises <= len(etapes):
            continue
        source = neutraliser(ctx.filename) or "source"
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


def _apercu(texte: str) -> str:
    propre = neutraliser(" ".join(texte.split())).lstrip("-• ")
    return propre if len(propre) <= _APERCU else propre[:_APERCU].rsplit(" ", 1)[0] + "…"
