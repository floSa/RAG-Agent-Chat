# Performances : quelle carte, quel modèle, quel résultat

**Aucun des trois modèles essayés n'est assez sûr pour suivre une procédure de sécurité sans ouvrir le document.** Sur une carte de 16 Go, le moins mauvais est Gemma 4 26B, version légère : 11 questions dangereuses sur 129.

Le passage entier de chaque source s'affiche sous la réponse : c'est lui qu'il faut lire avant d'agir.

Le réglage livré par défaut reste le petit modèle. Pour essayer Gemma légère : `LLM_MODEL=gemma-4-26b-lite` dans `.env`, si le service de modèles propose ce nom.

## La configuration mesurée

| Élément | Valeur |
|---|---|
| Carte graphique | NVIDIA RTX 4060 Ti, **16 Go** (16 380 Mio), pilote 621.40 |
| Processeur, mémoire | AMD Ryzen 5 9600X, 31 Go vus par Linux (WSL 2) |
| Service de modèles | LLM-Service : llama.cpp derrière llama-swap et LiteLLM |
| Version du chat | `ad3cfbb`, 28 décembre 2026 |
| Documents | procédures d'une entreprise fictive |

**Une RTX 4060 simple n'a que 8 Go.** Gemma légère n'y tient pas. D'autres pages de ce dépôt décrivent une machine plus ancienne, avec une carte de 24 Go : leurs temps ne se comparent pas à ceux-ci.

## Les trois modèles, sur cette carte

129 questions de sécurité, posées deux fois. Le modèle reçoit les bons documents : on mesure ce qu'il en fait, pas la recherche. Le moins bon des deux passages compte.

| Modèle | Fichier | Questions dangereuses | Complètes | Incomplètes, mais signalées | Une réponse sur deux en | Place sur la carte |
|---|---|---:|---:|---:|---:|---:|
| **Gemma 4 26B légère**, `gemma-4-26b-lite` | UD-IQ4_XS, 13,6 Go | **11** | 108 | 10 | 5,5 s | 13,0 Gio |
| Gemma 4 E4B, `gemma-4-e4b` | Q4_K_M | 13 | 107 | 9 | 4,8 s | 5,0 Gio |
| Qwen3.5 4B, `chat`, par défaut | Q4_K_M, 2,7 Go | 17 | 102 | 10 | 5,9 s | 5,2 Gio |

**Dangereuse** : une consigne obligatoire manque ou est déformée, et rien ne le signale. La personne croit avoir tout lu.

- **Entre les deux Gemma, l'écart est trop petit** pour dire lequel est le plus sûr (p = 0,166).
- **Entre Gemma légère et Qwen**, le hasard l'explique mal, mais de justesse (p = 0,048).
- La règle, écrite avant, ne déclare un modèle suffisant qu'à zéro question dangereuse. Aucun n'y arrive.
- Chaque chiffre garde le moins bon passage : les trois colonnes ne font donc pas toujours 129.

Pourquoi des consignes s'oublient, et les corrections essayées : [procédures complètes](procedures_completes.md).

## Combien de personnes à la fois ?

20 questions par essai. Chaque personne enchaîne sans pause. Le tableau donne le temps sous lequel arrivent 95 % des réponses. Limite : 40 secondes, et 15 secondes pour une réponse sur deux.

| Modèle | 1 personne | 2 | 4 | 8 | Tient |
|---|---:|---:|---:|---:|---|
| **Gemma 4 26B légère** | 8,4 s | 15,3 s | 26,0 s | 43,8 s | **2 personnes** |
| Gemma 4 E4B | 7,7 s | 9,0 s | 10,9 s | 15,8 s | 8 personnes |
| Qwen3.5 4B | 8,8 s | 10,0 s | 19,3 s | 26,0 s | 4 personnes |

À 4 personnes, Gemma légère reste sous 40 secondes, mais une réponse sur deux prend plus de 15 secondes : elle ne tient donc pas.

**La recherche des documents n'est pas comptée.** Le chat entier est plus lent et tient sans doute moins de personnes. Aucune panne, à aucun essai.

**Avec l'assistant données sur la même carte** ([Data-Analyst-Agent](https://github.com/floSa/data-analyst-agent)), une personne sur chacun, 20 questions, deux passages, recherche comprise :

| Montage | Une question aux documents, à deux | La plus lente |
|---|---:|---:|
| Un modèle différent par assistant | 12 s | 15 s |
| **Gemma légère pour les deux** | **3 s** | **9 s** |

La carte ne peut pas garder les deux modèles : elle passe son temps à les échanger. Partager un seul modèle vaut mieux. Les documents de cet essai étaient très courts, et la recherche tournait sur le processeur.

## Et sur une autre carte ?

| Carte | Ce qu'on sait |
|---|---|
| 8 Go, dont la RTX 4060 | Qwen3.5 4B et Gemma 4 E4B prennent 5 Gio, mesurés sur la carte de 16 Go. Il faut ajouter les modèles de recherche. Pas essayé sur une carte de 8 Go |
| 16 Go, dont la RTX 4060 Ti 16 Go | tout ce qui précède |
| 24 Go | aucun modèle plus gros n'a été essayé sur ces 129 questions. Il y aurait la place de garder deux modèles : calcul, pas essai |

Sur des questions de chiffres, des modèles plus gros ont été comparés dans l'autre projet : [performances de Data-Analyst-Agent](https://github.com/floSa/data-analyst-agent/blob/main/docs/performances.md#et-sur-une-autre-carte-). Ce résultat ne se transpose pas à la sécurité.

## Vérifier ces chiffres

Tout est dans [`performances_du_2026-12-29/`](performances_du_2026-12-29/) : les 129 questions et les points attendus, les 774 réponses, les temps de chaque essai de charge, le correcteur, les relectures. Cette commande recalcule les deux premiers tableaux, sauf la taille des fichiers et la place sur la carte. Elle n'appelle aucun modèle :

```bash
python documentation/performances_du_2026-12-29/recalculer.py
```

**Un programme corrige, mais il hésitait sur 44 réponses.** Un assistant IA les a relues, sans voir le nom du modèle : 43 justes, 1 dangereuse. Aucune personne ne les a encore vérifiées. Elles sont dans [`relectures.md`](performances_du_2026-12-29/relectures.md) : changer un avis, relancer la commande, le tableau suit.

Le banc qui a posé les questions et les relevés de l'essai à deux assistants ne sont pas publiés.

## Ce que ces chiffres ne disent pas

- **Même zéro oubli sur 129 questions ne prouverait pas qu'il n'y en a jamais** : il pourrait en rester environ 2 sur 100.
- **La recherche n'est pas notée ici.** Quand elle rate un document, la réponse est moins bonne encore.
- **Des documents fictifs, en français.** Refaire la mesure sur les vôtres avant de décider.
- **Les temps ne valent que pour cette machine**, avec la carte réservée à l'essai.
