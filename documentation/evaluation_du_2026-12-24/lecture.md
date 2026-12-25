# Première évaluation de l'agent, 24 décembre 2026

> Refaite le lendemain avec un juge différent et un outil de notation corrigé : [bilan du 25 décembre](../evaluation_du_2026-12-25/bilan.md).

Une petite évaluation, pour vérifier que la chaîne entière marche et apprendre à lire son rapport. **Elle ne dit pas si l'agent est bon** : 35 questions sur un corpus fictif de 17 documents, et un juge non validé.

| | A : réglages habituels de recherche | B : recherche volontairement réduite |
| --- | --- | --- |
| Sections données au modèle | 3 | 1 |
| Recherche hybride, traduction de la question | oui | non |
| Contexte autour des passages | 6 avant, 6 après | aucun |
| Recherches par question | 3 au plus | 1 |
| Rapport | [A](rapport_a_reglages_habituels.md) | [B](rapport_b_recherche_reduite.md) |

Les deux sont comparées dans [comparaison_a_b.md](comparaison_a_b.md). Sept réglages changent à la fois : l'écart ne dit pas lequel compte.

## Ce qu'on apprend

| Score (25 questions de réglage) | A | B |
| --- | --- | --- |
| Bon passage ramené | 65 % | 40 % |
| Réponses justes | 87 % | 64 % |
| Score pondéré | 83 % | 59 % |
| Temps médian | 6,7 s | 5,7 s |

1. **B est moins bonne partout où on l'attendait, mais le rapport conclut « peut venir du hasard »** (score pondéré : 1 question gagnée, 7 perdues, p = 0,07). Dans son tableau, le même écart est pourtant noté « réel : oui ». C'est la conclusion du test, question par question, qu'il faut retenir.
2. **Le juge se trompe assez pour peser sur cette conclusion.** Après relecture des huit questions qui changent, deux sont mal notées (Q-017 chez A, Q-015 chez B) : il reste 0 gagnée et 6 perdues, p = 0,03. C'est un indice en faveur de A, pas une preuve : la correction a été faite après avoir vu le résultat.
3. **Les tableaux des PDF sont abîmés à l'ingestion** : leurs cellules sont collées (« TGBTOrgane de séparationdépart du TGBT »). 6 des 10 passages non rattachés à l'index sont des tableaux, les 4 autres des images sans description. RAG-Ingestion-Pipeline désactive la lecture de la structure des tableaux (`do_table_structure=False`), par choix de vitesse : cause probable, non vérifiée.
4. **L'agent montre tout à tout le monde.** Les « fuites de droits » ne sont pas une panne : il n'a aucun filtre.

## Relecture des notes du juge

Les 26 notes « réponse juste » de A ont été relues, note du juge sous les yeux. Deux sont à revoir :

| Question | Note du juge | Relecture |
| --- | --- | --- |
| Q-017, limite de terre du site A | fausse | **juste** : 10 Ω attendu, 10 Ω répondu. Le juge compte un détail non mentionné comme une contradiction |
| Q-023, durée totale des coupures du site B | juste | **incomplète** : les six durées sont listées, le total n'est jamais donné. Le juge a fait l'addition lui-même |

Sur les 3 erreurs graves annoncées pour A, une seule tient : Q-007, où l'agent donne des réglages interdits à la personne qui les demande. Q-008 et Q-017 viennent d'une fidélité notée 0 et 0,25 alors que la valeur est bien dans les passages.

## Ce qui fausse ou limite ces chiffres

- **Le juge est le modèle qui répond** (`gemma-4-e4b`) : il peut être indulgent avec lui-même. Le modèle habituel de l'agent (`chat`) était saturé ce soir-là ; **il n'a pas été évalué**.
- **Les abstentions ont été recalculées avant la notation**, 5 réponses chez A et 3 chez B : l'agent disait « pas d'information sur *le budget 2027* », et la porte n'attendait que « sur *ce sujet* ». La règle est corrigée dans le code ; les réponses elles-mêmes n'ont pas été touchées.
- Les réponses de A et de B n'ont été produites qu'une fois : la variation d'un essai à l'autre est inconnue.
- La machine servait à d'autres travaux : les temps sont indicatifs.

## Reste à faire

1. Évaluer la configuration habituelle (`chat` répond, un autre modèle juge).
2. Passer à 100 questions au moins, et faire valider le juge par quelqu'un du métier.
3. Changer un seul réglage à la fois.
4. Essayer la lecture des tableaux dans l'ingestion, et mesurer « Passages du métier retrouvés » avant et après.

Pour reprendre, suivre [Lancer une évaluation](../evaluer_avec_rag_evaluation.md#lancer-une-évaluation) ; l'espace d'essai a été supprimé, il se recrée avec `evaluation/evaluation.sh monter`. B se relance ainsi :

```bash
evaluation/evaluation.sh servir LLM_MODEL=gemma-4-e4b AUTO_SELECT_TOP_K=1 HYBRID_SEARCH=false \
  CROSS_LINGUAL_SEARCH=false CONTEXT_WINDOW_BEFORE=0 CONTEXT_WINDOW_AFTER=0 \
  ADJACENT_SECTION_ELEMENTS=0 MAX_SEARCH_ITERATIONS=1
```
