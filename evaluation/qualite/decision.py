"""La règle de décision. Aucune mesure ici : des résultats entrent, un verdict sort.

Tout est comparé question par question à la référence. Les seuils sont dans
`seuils.toml`, écrits avant la première mesure.
"""

import tomllib
from dataclasses import dataclass, field
from math import comb
from pathlib import Path

SEUILS = Path(__file__).parent / "seuils.toml"

PASSE, RESERVE, BLOQUE, NON_MESURABLE = "PASSE", "RESERVE", "BLOQUE", "NON_MESURABLE"
_ORDRE = [PASSE, RESERVE, NON_MESURABLE, BLOQUE]


@dataclass(frozen=True)
class Seuils:
    risque_global: float
    tests: int
    essais_reference: int
    reference_stable: float
    essais_candidate: int
    echecs_confirmes: int

    @property
    def risque_par_test(self) -> float:
        return self.risque_global / self.tests


def lire_seuils() -> Seuils:
    return Seuils(**tomllib.loads(SEUILS.read_text(encoding="utf-8")))


@dataclass
class Verdict:
    etat: str
    raisons: list[str] = field(default_factory=list)
    a_regarder: list[str] = field(default_factory=list)
    gagnees: list[str] = field(default_factory=list)

    def ajouter(self, autre: "Verdict") -> None:
        self.etat = max(self.etat, autre.etat, key=_ORDRE.index)
        self.raisons += autre.raisons
        self.a_regarder += autre.a_regarder
        self.gagnees += autre.gagnees


def p_perte(gagnees: int, perdues: int) -> float:
    """Test des signes exact, d'un seul côté.

    Si la version valait la référence, chaque question qui change aurait une chance
    sur deux d'être une perte. Rend la probabilité d'en voir au moins autant.
    """
    n = gagnees + perdues
    return float(sum(comb(n, k) for k in range(perdues, n + 1)) / 2**n)


def stable(essais: list[bool], seuils: Seuils) -> bool | None:
    """Ce que la référence sait faire : oui, non, ou `None` si elle hésite."""
    taux = sum(essais) / len(essais)
    if taux >= seuils.reference_stable:
        return True
    return False if 1 - taux >= seuils.reference_stable else None


def confirme(essais: list[bool], seuils: Seuils) -> bool | None:
    """Le résultat de la version : réussi, échoué, ou `None` tant qu'il faut répéter."""
    if essais.count(False) >= seuils.echecs_confirmes:
        return False
    if essais.count(True) > seuils.essais_candidate - seuils.echecs_confirmes:
        return True
    return None


@dataclass(frozen=True)
class Comparaison:
    perdues: list[str]
    gagnees: list[str]
    instables: list[str]


def comparer(
    reference: dict[str, bool | None], version: dict[str, bool]
) -> Comparaison:
    """Les questions qui changent. Une question que la référence rate ou réussit
    selon les jours ne compte ni pour ni contre."""
    communes = sorted(reference.keys() & version.keys())
    return Comparaison(
        perdues=[q for q in communes if reference[q] is True and not version[q]],
        gagnees=[q for q in communes if reference[q] is False and version[q]],
        instables=[q for q in communes if reference[q] is None],
    )


def juger(nom: str, c: Comparaison, graves: set[str], seuils: Seuils) -> Verdict:
    """Une perte grave bloque seule. Les autres bloquent ensemble, si le hasard ne suffit pas."""
    verdict = Verdict(PASSE)
    if c.gagnees:
        verdict.gagnees.append(f"{nom} : corrigé pour {', '.join(c.gagnees)}")
    if perdues_graves := [q for q in c.perdues if q in graves]:
        verdict.ajouter(Verdict(BLOQUE, [f"{nom} : perte grave, {', '.join(perdues_graves)}"]))
    p = p_perte(len(c.gagnees), len(c.perdues))
    bilan = f"{nom} : {len(c.perdues)} perdue(s), {len(c.gagnees)} gagnée(s), p = {p:.3f}"
    if c.perdues and p <= seuils.risque_par_test:
        verdict.ajouter(Verdict(BLOQUE, [f"{bilan} ; perdues : {', '.join(c.perdues)}"]))
    elif len(c.perdues) > len(c.gagnees):
        verdict.ajouter(
            Verdict(RESERVE, a_regarder=[f"{bilan} ; perdues : {', '.join(c.perdues)}"])
        )
    return verdict
