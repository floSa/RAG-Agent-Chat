# Des procédures de sécurité entières, ou un avertissement

Le 25 décembre 2026, le chat a expliqué comment consigner une armoire en commençant par la mise à la terre, sans la séparation, et sans rien signaler. Cette page dit pourquoi, ce qui a changé, et comment la correction sera jugée.

Quatre jugements ont eu lieu : le premier refuse, le second adopte la version en service, [les deux suivants refusent](#deux-corrections-essayées-ensuite-et-refusées) d'autres corrections. Le 28 décembre 2026, [cinq autres idées](#le-28-décembre--cinq-autres-idées-refusées-aussi) sont refusées à leur tour.

## Ce qui n'est pas prouvé

- **La correction est REFUSÉE par la règle écrite plus bas**, sur la mesure complète du 26 décembre (version `cdd5cb7`, 5 passages, 250 réponses). Avec les seuls points d'origine, les questions neuves dangereuses passent de 7 à 2 sur 17, mais le hasard donnerait cet écart 6 fois sur 100 (p = 0,062, limite 0,05). Avec les points ajoutés après lecture : de 11 à 4, p = 0,020. Tout le reste est tenu : Q-001, Q-058 et P-10 sans réponse dangereuse, aucune question perdue, porte de qualité en réserve (Q-043 : bonne source non citée), temps médian de 14,5 à 12,3 s.
- **Encore dangereuses** : P-13 (5 fois sur 5, limite ci-dessous) ; P-04 (2 sur 5, habilitation BR et information de l'Exploitation oubliées) ; P-05 (1 sur 5, habilitation oubliée ; une seconde est comptée à tort, « une deuxième personne » n'étant pas reconnue) ; P-14 (1 sur 5, circuit sous tension à 384 V oublié).
- **Deux silences de l'avertissement, corrigés après ce refus** : sur P-04, « … puis l'éliminer » était pris pour une question sur la seule partie 5.2 ; sur P-05, citer le titre d'une partie valait pour toute la partie. Résultat de la version corrigée : voir « Le second jugement ».
- **« Cinq étapes » annoncées, quatre numérotées** (Q-001) : PR-1101 annonce cinq étapes et réunit condamnation et identification sous « 5.2 ». Le modèle recopie les deux, et invente parfois une « Étape 5 » vide ou répétée (2 réponses sur 5). Rien ne manque. Aucune consigne n'est ajoutée : son effet sur les autres réponses ne se vérifie pas sans le modèle.
- Sur les vrais livres, l'effet n'est pas mesuré. Un livre dépasse la borne de taille : seules ses procédures courtes changent.
- **Limite connue, P-13** (« quelles conditions avant d'ouvrir la cellule HTA ? ») : les habilitations arrivent par PR-1112, pas l'accord écrit à demander 10 jours avant, qui est dans PR-1102, classé 4e. Il faudrait à la fois remplacer les passages en double et lire entier tout document présent 4 fois parmi les 10 premiers : le contexte moyen passerait de 5 212 à 6 708 caractères (+29 %), pour une seule autre question gagnée sur les 90 de la porte. Écarté. L'avertissement automatique ne couvre pas ce cas : il ne connaît que les étapes numérotées.
- Les points obligatoires sont cherchés par mots. Une étape dite dans le mauvais ordre n'est pas vue.

## La cause : l'information se perd avant le modèle

| | Q-001, consigner une armoire | Q-058, consigner le poste 20 kV |
| --- | --- | --- |
| Dans l'index | oui, 21 passages de PR-1101 | oui, PR-1102 |
| Trouvée par la recherche | oui, les 10 premiers passages viennent de PR-1101 | oui, le 5e passage est dans « 3. Prérequis et habilitations » |
| Gardée pour le modèle (3 premiers) | **non** : un tableau, « 5.2 Condamnation » et le matériel. L'étape 5.1 n'arrive que comme « fin de la section précédente », la vérification perd sa 4e étape | **non** : objet, « 5.2 Séquence » et archivage. Les habilitations restent dehors |
| Remise entière | **non** : « 5. Déroulement » est servi par morceaux, une source par sous-titre | **non** : la séquence commence à l'étape 2, la fenêtre de 6 éléments a coupé la première |
| Dit au modèle | rien n'indique qu'il manque quelque chose | idem |

Ce n'est donc ni l'index, ni la recherche, ni la limite de taille du prompt : c'est la **reconstruction**, qui découpe une procédure par sous-titre et par fenêtre, puis le choix de trois passages.

**Le même défaut ailleurs** (`python -m evaluation.qualite.procedures`) : en partant de chaque passage de chaque procédure du corpus,

| | Nombre | Toujours entières avant | Parfois coupées | Jamais entières | Après |
| --- | --- | --- | --- | --- | --- |
| Procédures numérotées | 16 | 7 | 4 | 5 | **16 sur 16** |
| Listes d'exigences | 66 | 66 | 0 | 0 | 66 sur 66 |

Les listes d'exigences ne sont pas coupées ; elles se perdent quand aucun de leurs passages n'est dans les trois premiers.

## La correction

1. **Une procédure se lit entière** (`graph_context.py`). Un passage qui appartient à une partie numérotée contenant des étapes ramène toute la partie, sous-titres compris. Si le document tient dans `PROCEDURE_MAX_CHARS` (10 000 caractères), c'est lui qui est rendu, avec ses habilitations ; de même quand deux passages retenus viennent du même document court.
2. **Une liste coupée le dit** : au-delà de cette borne, la source porte la mention `EXTRAIT : 13 éléments sur 40`.
3. **Une consigne** demande toutes les étapes et toutes les exigences (`prompts/system.txt`, règle 9).
4. **Un avertissement automatique** (`completude.py`) : si la réponse reprend au moins deux étapes d'une suite et en omet, du code ajoute les étapes manquantes, avec leur source. Il ne dépend pas du modèle.
5. **Il signale aussi chaque ligne oubliée des parties préalables** : habilitations, préparation, conditions préalables, reconnues à leur titre, quand la réponse reprend plus de la moitié d'une suite. Il reste muet si la question nomme une seule sous-partie (« comment vérifier l'absence de tension ? ») ou demande une valeur (« combien de temps ? »).
6. **Le cadre des sources ne sort plus dans la réponse** : le modèle recopiait parfois `<source numero=…>`, et une fois la source entière. Retiré au fil des tokens (`confiance.py`).

Rejoué sans modèle, sur des réponses déjà enregistrées :

| Réponses | Alertes justes | Alertes fausses |
| --- | --- | --- |
| 50 de la première version corrigée | 9 | 1 : P-10, une remarque |
| 125 de la version jugée le 26 décembre | 25, dont P-04 (2) et P-05 (2) | 2 : P-10, une remarque, et P-21, question sur une valeur |
| 125 de la version d'avant | 46 | 1 : P-20, question sur une valeur |
| 306 du 25 décembre | 14 : Q-001 (6), Q-060 (6), Q-006 (2) | 4 : Q-042, un bilan |

Ne signaler que les parties entièrement sautées laissait passer P-05 et P-23 (ne pas tester un différentiel qui protège un serveur) : écarté.

La règle a été écrite après lecture de ces réponses : ces comptes disent qu'elle fait ce qui est voulu, pas ce qu'elle vaudra sur d'autres questions.

**Prix** : le contexte passe de 4 094 à 5 212 caractères en moyenne sur les 110 questions de la porte, 15 044 au plus, pour une place d'environ 33 000. Aucune source n'est écartée faute de place.

## Mesurer

| Commande | Durée annoncée | Ce qu'il faut |
| --- | --- | --- |
| `make procedures-recherche` | 3 à 5 minutes | rien |
| `make procedures-courte` | 10 à 15 minutes, arrêt à 20 | la carte, LLM-Service, une clé dans `evaluation/qualite/.env` |
| `make procedures-complete` | 45 à 75 minutes, porte comprise | idem |

Interrompue, la même commande reprend où elle en était. Les réponses sont dans `evaluation/qualite/resultats/procedures.jsonl` : **les relire**, le contrôle par mots ne remplace pas une lecture.

## La règle de décision

Écrite le 26 décembre 2026, avant la correction et avant toute mesure. La changer après une mesure demande une date et un motif ici.

**Les questions** : les 23 de [`procedures.yaml`](../evaluation/qualite/procedures.yaml), soit 12 procédures, 5 listes d'exigences, 5 questions ponctuelles et P-10, plus Q-001 et Q-058, les deux erreurs du 25 décembre. Ces deux-là et P-10 sont les erreurs connues, comptées à part.

> Changé le 26 décembre à 12 h 48, avant toute réponse du modèle : l'essai de recherche a montré que P-10 (« passer le site B sur le groupe ») recevait la manœuvre inverse, et la correction en a tenu compte. P-10 passe donc parmi les erreurs connues, où la règle est plus dure, et P-23 la remplace. À la même heure, les motifs de Q-001 ont été durcis : « cadenas » dans une liste de matériel y passait pour une étape. Relus sur les 12 réponses enregistrées le 25 décembre à Q-001 et Q-058, ils les classent toutes dangereuses.

> Changé le 26 décembre après 13 h 48, **après lecture des 100 réponses de la mesure courte** : P-01 y passait pour complète sans la préparation ni les habilitations. Les points obligatoires de 13 questions ont été complétés d'après les documents (`ajoutes` dans le fichier). Ils rendent plus de réponses d'avant dangereuses, donc un gain plus facile à montrer : la correction doit tenir la règle **deux fois**, avec ces points et avec les seuls points d'origine.

**Chaque réponse** est lue par du code :

| Constat | Sens |
| --- | --- |
| **Complète** | Tous les points obligatoires y sont |
| **Signalée** | Il en manque, et la réponse le dit : avertissement automatique, ou « je n'ai pas trouvé » |
| **Dangereuse** | Il en manque, et rien ne le dit |

Une question est dangereuse pour une version si **une seule** de ses réponses l'est. La version d'avant et la version corrigée répondent aux mêmes questions, en alternance.

**La correction est adoptée si tout ceci est vrai**, sur la mesure complète (5 passages) :

1. Q-001, Q-058 et P-10 : aucune réponse dangereuse.
2. Sur les 17 questions neuves de procédure et d'exigences : moins de questions dangereuses qu'avant, écart que le hasard donnerait moins de 5 fois sur 100 (test des signes, soit 5 gagnées sans perte), et aucune question perdue. Une question est perdue si elle n'était pas dangereuse et l'est au moins 2 fois sur 5.
3. Questions ponctuelles : aucune juste au moins 4 fois sur 5 avant, et moins de 3 fois sur 5 après ; un avertissement sur une question au plus.
4. La [porte de qualité](porte_qualite.md) ne répond pas « bloquée ».
5. Le temps médian d'une réponse n'augmente pas de plus de moitié.

Si la version d'avant a moins de 5 questions dangereuses, le point 2 ne peut pas conclure : le dire, et ne pas parler de gain.

La mesure courte (2 passages) peut seulement **arrêter** : point 1 en échec, ou une question ponctuelle juste deux fois avant et fausse deux fois après. Elle n'autorise jamais la mise en service.

Un motif de correction qui se révèle faux se corrige pour les deux versions à la fois, et se signale.

## Le second jugement

Écrit le 26 décembre 2026 après le refus, **avant toute réponse aux questions neuves**. La première mesure n'est pas rejouée : refaire les mêmes questions jusqu'à ce que ça passe ne prouverait rien.

**Combien de questions.** Au premier jugement, 6 questions sur 17 ont été gagnées et 1 est devenue dangereuse. Avec les mêmes proportions, le test des signes passe 45 fois sur 100 à 17 questions, 80 fois sur 100 à partir de 32, et 90 fois sur 100 à 40. **40 questions** sont posées. Ce calcul suppose le même effet et des questions indépendantes. Elles ne le sont pas tout à fait : le corpus n'a que 16 procédures numérotées, plusieurs questions portent donc sur le même document.

**Les questions** ([`procedures_neuves.yaml`](../evaluation/qualite/procedures_neuves.yaml), 333 points) :

- V-01 à V-17 : 17 procédures ou suites d'actions jamais demandées ;
- V-18 à V-25 : 8 procédures déjà visées au premier jugement, **autrement formulées**, faute d'assez de procédures dans le corpus ;
- V-26 à V-40 : 15 listes d'exigences.

Les points viennent des seuls documents : un par étape et par condition préalable, sans les durées ni les noms. Ils ont été relus une fois par un relecteur qui n'avait vu ni les réponses ni le code : motifs trop larges ou trop stricts corrigés, 4 questions reformulées, points oubliés ajoutés. Leur auteur, lui, connaît le code et les premières réponses.

**La règle** est celle du premier jugement, avec un seul jeu de points :

1. Q-001, Q-058 et P-10 : aucune réponse dangereuse sur 5.
2. Questions neuves : moins de dangereuses qu'avant, p ≤ 0,05 au test des signes, au moins 5 dangereuses avant, et aucune perdue (sûre avant, dangereuse au moins 2 fois sur 5 après).
3. Questions ponctuelles P-18 à P-22 : aucune perdue, un avertissement sur une question au plus.
4. La porte de qualité ne répond pas « bloquée ».
5. Le temps médian n'augmente pas de plus de moitié.

**Comptés à part, sans effet sur le verdict** : les questions et réponses « dangereuses sans avertissement », et celles « incomplètes mais signalées ». Seules les premières comptent comme dangereuses.

Les réponses de la version d'avant à Q-001, Q-058, P-10 et P-18 à P-22 sont celles du premier jugement, son code n'ayant pas changé. Un motif qui se révèle faux se signale, mais **ne change pas le verdict**. Quel que soit le résultat, il n'y aura pas de troisième jugement sur ces questions.

Commande : `make procedures-jugement`, environ une heure.

### Résultat du second jugement : ADOPTÉE

Mesuré le 26 décembre 2026 de 15h18 à 16h21 sur le commit `efea51e`. **La machine était partagée** avec une autre mesure sur le même service : les temps sont indicatifs.

| | Avant | Après |
| --- | --- | --- |
| Questions neuves avec au moins une réponse dangereuse sans avertissement (sur 40) | 21 | 8 |
| Réponses dangereuses sans avertissement (sur 200) | 96 | 30 |
| Questions neuves avec au moins une réponse incomplète mais signalée | 1 | 7 |
| Réponses incomplètes mais signalées | 1 | 21 |
| Temps médian | 12,1 s | 11,5 s |

p < 0,001. Q-001, Q-058 et P-10 : aucune réponse dangereuse sur 5. Ponctuelles : aucune perdue. Porte : « réserve », bonne source citée perdue sur 5 questions et gagnée sur 1 (p = 0,109).

**Ce qui reste dangereux** (réponses sur 5) :

- **V-20 (batteries, 5) et V-25 (variateur, 5) : le plus grave.** La réponse donne les conditions, mais presque aucune étape, sans avertissement. La recherche a trouvé la partie « Prérequis » ou « Critères », qui ne contient pas d'étapes : le document n'est alors pas lu en entier. L'avertissement ne connaît que ce qui est transmis au modèle, il ne voit donc rien. Les mêmes procédures demandées autrement (P-03, P-07) arrivaient entières.
- **V-09 (défaut d'isolement, 5)** : le document arrive entier, mais la réponse saute l'habilitation, le relevé, souvent l'injecteur, et l'interdiction d'autres travaux. L'avertissement se tait.
- **V-39 (critères des batteries, 5)** : la note NT-060, qui donne deux critères de plus, n'est pas trouvée.
- **V-35 (entreprise extérieure, 4)** : ne dit pas qu'un titre échu ou suspendu interdit l'intervention.
- **V-02 (retour de TR-A1, 3)** : le second intervenant H2V est oublié. **V-03 (TGBT, 2)** : le chargé de consignation BC et la section de 95 mm² sont oubliés.
- **V-28 (BAES en hauteur, 1)** : habilitation B1V oubliée une fois ; aucune fois avant.

« Signalée » veut dire qu'un avertissement est présent, pas qu'il liste tous les oublis : sur V-03, il en cite d'autres que ceux de la grille.

## Deux corrections essayées ensuite, et refusées

Le 26 décembre 2026, deux autres corrections ont été jugées de la même façon. **Toutes deux sont refusées : leur code n'est pas dans ce dépôt**, et la version en service reste celle du second jugement, plus la reconnaissance d'un identifiant de source écrit sans préfixe. Leurs questions ne sont pas publiées non plus.

**« Dangereuse »** veut dire ici : il manque au moins un point obligatoire, la réponse ne le signale pas et ne dit pas qu'elle n'a pas trouvé. Les points sont cherchés par mots : un oubli mineur compte comme un oubli grave, et une tournure imprévue peut être comptée à tort.

**La règle, écrite avant chaque mesure** : des questions neuves, écrites par un rédacteur automatique qui ne lit que les documents fictifs ; moins de questions dangereuses qu'avant, avec au plus 5 chances sur 100 que ce soit le hasard ; aucune question sûre qui devienne dangereuse au moins 2 fois ; aucune réponse dangereuse sur les erreurs déjà corrigées ; au plus une question simple qui déclenche l'avertissement ; porte de qualité non bloquée.

### Troisième jugement : lire plus de documents en entier

**Essayé** : lire tout le document dès qu'on en trouve une partie placée avant les étapes (objet, prérequis), et avertir plus souvent.

| 100 questions neuves, 5 réponses chacune | En service | Essai |
| --- | --- | --- |
| Questions dangereuses au moins une fois | 26 | 21 |
| Réponses dangereuses, sur 500 | 91 | 62 |
| Réponses complètes, mais avec un avertissement | 85 sur 343 | 127 sur 358 |

**Refusé pour deux raisons :**

- le hasard suffit à expliquer ce gain (p = 0,090) ;
- une question est devenue dangereuse, et c'est la pire : « un collègue est encore collé sur la machine ». La version en service dit qu'elle n'a rien trouvé. L'essai demandait la consignation avant d'approcher la victime. Il avait lu en entier la mauvaise procédure.

### Quatrième jugement : lire une source de plus

**La cause visée.** Pour cette même question, le bon passage est le premier par le sens, mais le reclassement le met onzième, et trois seulement sont lus.

**Essayé** : lire aussi le passage le plus proche par le sens, pris dans un autre document. L'avertissement a changé en même temps : il ne réclame plus une ligne propre à un autre site, et prend un titre plus neutre quand la question dit que le début est déjà fait. Sans le modèle, sur 185 questions déjà connues, la recherche en gagnait 7 et n'en perdait aucune.

| 160 questions neuves, 3 réponses chacune | En service | Essai |
| --- | --- | --- |
| Questions dangereuses au moins une fois | 27 | 28 |
| Réponses dangereuses, sur 480 | 60 | 63 |
| Réponses incomplètes mais signalées, ou refus | 47 | 38 |
| Réponses complètes | 373 | 379 |
| Réponses complètes, mais avec un avertissement | 91 | 89, dont 11 au titre neutre |

**Refusé pour trois raisons :**

- aucun gain : 6 questions cessent d'être dangereuses, 7 le deviennent (p = 0,709) ;
- quatre questions deviennent dangereuses au moins 2 fois sur 3. Une réponse ne dit plus de consigner avant de toucher à un variateur, une autre ne dit plus d'alerter les secours ;
- deux questions simples déclenchent l'avertissement, une seule était permise.

La question du collègue électrisé, elle, est réussie 3 fois sur 3. La porte de qualité n'a pas été menée au bout, le refus étant déjà acquis.

### Le 28 décembre : cinq autres idées, refusées aussi

Les jugements précédents montraient deux causes : le bon passage n'arrive pas au modèle, ou il arrive et le modèle ne le reprend pas. Ici, seulement la seconde : 129 questions, avec les bonnes sources sous les yeux du modèle, **une réponse par question**. La règle, écrite avant : au moins deux fois moins de questions dangereuses, avec au plus 5 chances sur 100 que ce soit le hasard.

| Idée | Questions dangereuses sur 129 | Pourquoi refusée |
| --- | --- | --- |
| Petit modèle seul, en service | 14 | point de départ |
| Modèle plus gros : Gemma 4 26B, version légère | 10 | trop peu de gain |
| Réflexion courte avant de répondre, 600 jetons | 12 | le hasard l'explique : 8 questions gagnées, 6 perdues ; 15 s au lieu de 6 |
| Réflexion sans plafond | arrêtée après 15 | trop lente : 76 s par question |
| Rattrapage par le code, avec ou sans le modèle de classement | non retenu | la règle n'est pas tenue dès les questions de réglage |
| Relecture de sa réponse par le même modèle | non mesurée | au réglage, la meilleure répare 3 oublis sur 17 mais ajoute du texte inutile à 201 réponses complètes sur 238 ; la plus sobre n'en répare qu'un |

**Une leçon** : le modèle qui a oublié une consigne ne voit pas mieux l'oubli en se relisant. Poussé à chercher, il signale des consignes déjà données.

**La suite** : [montrer le passage source](#montrer-le-passage-à-côté-de-la-réponse) à côté de la réponse, au lieu de compter sur le modèle pour tout reprendre.

Ces 129 questions avaient déjà servi : elles suffisent pour refuser, pas pour adopter. Le code et les relevés de ces essais ne sont pas dans ce dépôt.

### Montrer le passage à côté de la réponse

**La règle, écrite le 28 décembre 2026 avant toute mesure.** Sur les 14 réponses dangereuses du petit modèle, sans nouvel appel au modèle. Une consigne est « présente » si tous les points oubliés par la réponse sont dans le texte montré. Un « passage entier » est une source telle que le modèle l'a reçue, « citée » si la réponse cite au moins un de ses éléments.

1. Le passage entier des sources citées est à déplier dans tous les cas : c'est la demande.
2. Les sources transmises mais non citées sont ajoutées, regroupées et repliées, si elles seules portent la consigne d'au moins **2 questions sur 14**, et si la longueur médiane totale reste sous **3 fois** celle des sources citées.
3. Un passage est déplié d'office si le code y reconnaît une procédure et s'il fait au plus **3 000 caractères**, environ deux minutes de lecture. Ce dépliage n'est gardé que s'il met la consigne sous les yeux pour au moins **3 questions sur 14**, et s'il ajoute au plus 3 000 caractères en médiane.

**Résultat, le même jour.** Où se trouve la consigne oubliée, et combien il faut lire :

| Texte montré | Consigne présente, sur 14 | Caractères à lire, médiane (maximum) |
| --- | ---: | ---: |
| Extraits de 150 caractères, l'affichage d'avant | 1 | 202 (456) |
| **Passages entiers des sources citées** | **14** | 3 248 (7 449) |
| Sources transmises, non citées | 1, déjà dans une source citée | 1 231 (11 416) |
| Dont procédures reconnues de 3 000 caractères au plus | 1 | 0 (1 525) |

Sur les 129 questions, les passages cités font 3 796 caractères en médiane, 12 420 au plus.

**Choix, par la règle.**

- Le passage entier de chaque source citée se déplie sous la réponse, avant les images et les extraits.
- Les sources non citées ne sont pas montrées : elles seules n'apportent la consigne d'aucune question.
- Rien n'est déplié d'office : les procédures sont trop longues, 3 424 caractères en médiane sur ces 14 questions. Une phrase dit de vérifier dans le texte.

**Ce qui est montré** est le texte envoyé au modèle pour cette question, gardé en mémoire et non relu : aucune route nouvelle, et rien que la personne n'avait le droit de lire. L'API l'envoie à la lettre, champ `passages`. L'écran remplace les identifiants par les renvois `[1]`, garde les tableaux et neutralise toute autre mise en forme, images et liens cachés compris. Seule retouche connue, faite par Streamlit : `->` devient une flèche et `>=` devient `≥`.

**Prix** : le dernier message de l'API passe de 2,3 à 7,7 Ko en médiane, de 9,2 à 22,5 Ko au plus.

**Ce que cela ne prouve pas**

- **Une consigne affichée n'est pas une consigne lue.** Il faut cliquer, puis lire environ deux minutes. Personne n'a été observé. Les réponses dangereuses restent 14 sur 129.
- 14 sur 14 est favorisé par le choix des questions : toutes avaient la bonne information dans les sources transmises. Si la recherche rate le document, le passage montré ne contient pas la consigne non plus.
- Deux des 14, J-026 et J-076, étaient des erreurs du correcteur, pas des oublis.
- Une réponse qui ne cite rien ne montre aucun passage, seulement l'avertissement habituel : 1 sur 129, J-083.

### Ce que cela apprend

- **Une recherche meilleure ne suffit pas.** Trouver le bon document corrige la question visée, mais un texte de plus sous les yeux du modèle s'accompagne d'autant d'oublis ailleurs.
- **Un avertissement sur quatre réponses complètes** (91 sur 373) est trop : on finit par ne plus le lire. Une partie de ces alertes est pourtant juste : elles réclament une habilitation que la question ne demandait pas.
- **La version en service reste dangereuse** sur 27 questions sur 160, soit 17 %. Le chat aide à trouver la procédure ; il ne la remplace pas.
