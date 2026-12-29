# Réponses relues

Le programme trouvait tous les points attendus dans ces 44 réponses, mais une consigne y semblait niée. Un assistant IA les a lues
le 29 décembre 2026, sans voir le nom du modèle : 43 justes, 1 dangereuse. **Aucune personne ne les a encore vérifiées.**
Pour changer un avis : remplacer le mot après « Lecture : », puis relancer `recalculer.py`.

## J-146-0ea834004e92

Lecture : juste

**Question.** Black-out total à Brévannes à l'instant : que faire dans le premier quart d'heure côté groupe et ateliers ?

**Doute.** `peut-être nié : (?<![\d,.])2 ?(min|mn)|deux minutes`

> Dans le cadre d'une perte totale d'alimentation électrique, voici les actions à mener durant les 15 premières minutes concernant le groupe électrogène et les ateliers :
>
> ### Actions concernant le groupe électrogène
> *   **Vérification du démarrage :** Il faut vérifier si le groupe électrogène a démarré [src:42bb378330]. Sur le site A, le groupe GE-A doit démarrer et prendre la charge en moins de 15 secondes [src:42bb378330].
> *   **Démarrage manuel :** Si le groupe n'a pas démarré après 2 minutes, il est nécessaire de tenter un démarrage manuel et le basculement en suivant la procédure PR-1111 [src:f1c4086e60].
> *   **Gestion spécifique au Site A :** L'onduleur OND-A dispose d'une autonomie de 15 minutes au nominal [src:76a8716e22]. Si le groupe n'est pas en charge après 10 minutes, il faut procéder à l'arrêt propre des serveurs et des automates [src:76a8716e22].
>
> ### Actions concernant les ateliers
> *   **Mise en sécurité :** Les ateliers doivent être mis en sécurité conformément à la procédure PR-1116 [src:8f10bbc388]. Cela comprend :
>     *   L'arrêt des machines [src:8f10bbc388].
>     *   L'ouverture des départs non prioritaires [src:8f10bbc388].

## J-146-183256e43820

Lecture : juste

**Question.** Black-out total à Brévannes à l'instant : que faire dans le premier quart d'heure côté groupe et ateliers ?

**Doute.** `peut-être nié : (?<![\d,.])2 ?(min|mn)|deux minutes`

> Voici les actions à mener dans le premier quart d'heure (0 à 15 minutes) en cas de black-out total, concernant le groupe électrogène et les ateliers :
>
> ### Groupe Électrogène
> *   **Vérifier le démarrage automatique :** Sur le site A, le groupe GE-A doit démarrer et prendre la charge en moins de 15 secondes. [src:42bb378330]
> *   **Intervention manuelle si échec :** Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et effectuer le basculement selon la procédure PR-1111. [src:f1c4086e60]
>
> ### Ateliers et Équipements
> *   **Mise en sécurité des ateliers :** Arrêter les machines et ouvrir les départs non prioritaires selon la procédure PR-1116. [src:8f10bbc388]
> *   **Gestion spécifique du site A (avec onduleur) :** L'onduleur OND-A tient 15 minutes au nominal ; si le groupe n'est pas en charge après 10 minutes, arrêter proprement les serveurs et automates. [src:76a8716e22]
> *   **Gestion spécifique du site B (sans onduleur centralisé) :** Surveiller la température des fours de traitement thermique et décider avec Sophie Lenoir du sort des charges en cours. [src:458c0c361c]

## J-097-1b1554028f2d

Lecture : juste

**Question.** Essai programmé à Lavernay : comment je transfère à la main les départs prioritaires sur GE-A ?

**Doute.** `peut-être nié : alarme`

> Pour effectuer un basculement manuel (essai ou coupure programmée) afin de transférer les départs prioritaires sur le groupe GE-A, vous devez suivre les étapes suivantes :
>
> ### Prérequis et habilitations
> *   La manœuvre doit être réalisée par un technicien habilité **BR**, ou par un agent d'Exploitation habilité **BE Manœuvre** ayant été formé à cette procédure [src:d058a69f47].
>
> ### Procédure de basculement manuel
> 1.  **Préparation** : Prévenir le responsable Exploitation et vérifier qu'aucune alarme n'est présente sur le groupe [src:d3bad8c07d].
> 2.  **Démarrage du groupe** : Démarrer le groupe en mode manuel et attendre sa stabilisation à 400 V et 50 Hz (ce processus prend environ 1 minute) [src:36f2c8e200].
> 3.  **Délestage** : Procéder au délestage des départs non prioritaires au niveau du TGBT [src:a12411a0f1].
> 4.  **Commutation** : Commander le passage de l'inverseur en position « Groupe » [src:3bc1d82813].
> 5.  **Contrôle** : Vérifier les tensions et les courants sur les trois phases [src:fc23ff0ef5].
>
> ### Points de vigilance
> *   **Continuité de service** : Pendant le basculement, l'onduleur OND-A assure la continuité des charges sensibles du site A [src:6010caf317].
> *   **Limitation de charge** : La charge du groupe pendant le secours ne doit pas dépasser 80 % de sa puissance, soit 400 kVA pour GE-A [src:eddb12a54b].
> *   **Délai de performance** : Le démarrage et la prise de charge doivent être obtenus en moins de 15 secondes [src:a750e8eb8f].
>
> **Attention, procédure incomplète.**
>
> PR-1111 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 1 élément(s) sur 3 manquent.
> - La puissance du groupe étant inférieure à celle des transformateurs, seuls les départs prioritaires sont secourus : la liste figure sur la porte du TGBT et… [src:89353bb155]
>
> Lire la source entière avant d'agir.

## J-016-1d8363d53d77

Lecture : juste

**Question.** Je dois consigner TR-A1 en laissant TR-A2 en service : que faut-il régler avant la première manœuvre ?

**Doute.** `peut-être nié : couplage ;; (?<![\d,.])1\s?000\s?kva|(?<![\d,.])1 mva`

> Pour consigner le transformateur TR-A1 tout en laissant le TR-A2 en service sur le site A, les éléments suivants doivent être réglés ou vérifiés avant la première manœuvre :
>
> *   **Accord de l'Exploitation :** Le responsable Exploitation du site doit donner son accord écrit au moins 10 jours ouvrés avant la coupure [src:ee03bc7b42].
> *   **Gestion de la charge (Délester les ateliers) :** Sur le site A, lorsqu'un seul transformateur est consigné, il est nécessaire de délester les ateliers non prioritaires, car l'autre transformateur ne peut reprendre que 1 000 kVA par le couplage du TGBT-A [src:918ad0dd79].
> *   **Vérification documentaire :** Il faut vérifier le bon de travail ainsi que l'accord écrit de l'Exploitation [src:253b215e02].
> *   **Information du poste de garde :** Il convient de prévenir le poste de garde de l'heure de début de la manœuvre [src:3a3efba671].
>
> **Attention, procédure incomplète.**
>
> PR-1102 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 4 élément(s) sur 5 manquent.
> - La consignation HTA est réalisée par un chargé de consignation habilité HC, assisté d'un second intervenant habilité H2V présent pendant toute la manœuvre. [src:e6a4c016d0]
> - Au sein du service, Nadia Coste (HC, H2V) est la chargée de consignation HTA pour les deux sites ; Karim Benali (H2V) peut tenir le rôle de second intervenant… [src:01d2d2bc5e]
> - Une manœuvre HTA n'est jamais réalisée par une personne seule. [src:00508a276d]
> - Les réglages des protections du poste ne doivent pas être modifiés à cette occasion ; ils sont décrits dans la note NT-051. [src:cb2e175e0d]
> PR-1102 : 1 étape(s) sur 4 ne sont pas reprises ci-dessus.
> - 3. Sur le site B, la consignation de TR-B1 prive le site de toute alimentation réseau : basculer au préalable sur le groupe électrogène GE-B (400 kVA) selon la… [src:6ccf478d02]
>
> Lire la source entière avant d'agir.

## J-013-20674461818d

Lecture : juste

**Question.** Nous sommes deux à intervenir sur AD-A10 : comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension ?

**Doute.** `peut-être nié : pancarte ;; clés?.{0,60}(tiers|autrui|quelqu.un|confié|collègue)|(confi|prêt).{0,40}clé`

> Voici la procédure complète pour gérer les cadenas et les clés lors d'une intervention sur l'armoire AD-A10, de la condamnation jusqu'à la remise sous tension.
>
> ### 1. Condamnation et identification
> *   **Placement des cadenas :** Chaque intervenant pose son propre cadenas personnel sur l'organe de séparation (le départ du TGBT ou l'interrupteur de tête). Aucune clé n'est confiée à un tiers. [src:5a181363e9]
> *   **Pancarte :** Une pancarte « Ne pas manœuvrer - consignation en cours » est posée sur l'organe de séparation. Elle doit être rigide et porter le nom et la date. [src:babfa5aa5f]
> *   **Identification :** Sur le terrain, l'armoire (AD-A10) est identifiée par son repère et comparée avec le bon de travail et le schéma unifilaire à jour disponible sur place. En cas de doute, la consignation est interrompue. [src:2715c06a7d]
>
> ### 2. Vérification d'absence de tension (VAT)
> *   **Test préalable :** Le vérificateur d'absence de tension (VAT) est testé sur une source connue avant toute mesure. [src:78b0e73b6b]
> *   **Mesures :** Sur le site A (régime TN-S), on mesure entre phases, entre chaque phase et le neutre, ainsi qu'entre chaque conducteur actif et le PE (10 mesures). [src:dd9089cb2c]
> *   **Test post-mesure :** Le VAT est testé de nouveau sur la source connue après les mesures. [src:82ad883119]
>
> ### 3. Mise à la terre et en court-circuit (MALT-CC)
> *   **Raccordement :** D'abord, la pince de terre est raccordée au collecteur de terre de l'armoire, puis les pinces sur chaque conducteur actif au plus près de la zone de travail. [src:471afa6de7]
> *   **Délai :** La MALT-CC doit être posée dans les 5 minutes qui suivent la VAT ; sinon, la VAT est refaite. [src:505444378d]
>
> ### 4. Déconsignation et remise sous tension
> La déconsignation suit l'ordre inverse des étapes de consignation :
>
> 1.  **Retrait de la MALT-CC :** Elle est retirée en premier. [src:1923b7032a]
> 2.  **Vérification du personnel et des outils :** On vérifie que tout le personnel a quitté la zone et que les outils sont récupérés. [src:1923b7032a]
> 3.  **Retrait des cadenas :** Les cadenas sont retirés par leurs propriétaires respectifs (chaque intervenant). [src:1923b7032a]
> 4.  **Prévention du responsable Exploitation :** Avant la remise sous tension, le responsable Exploitation du site (Paul Verdier pour le site A) est prévenu. [src:1923b7032a]
> 5.  **Remise sous tension :** Elle est réalisée par un chargé de consignation habilité BC (ou BR pour sa propre intervention). [src:131751844d]
>
> **Note spécifique pour la remise sous tension en cas d'urgence (PR-1116) :**
> Si la mise hors tension a été effectuée dans le cadre d'une urgence (ex. incident électrique), la remise sous tension est réalisée par un technicien de maintenance habilité BR après diagnostic : identification de la cause, consignation selon la PR-1101, réarmement du coup-de-poing à l'aide de sa clé, puis fermeture du départ au TGBT. [src:b3ee21962b]
>
> **Enregistrement :**
> Le chargé de consignation remplit le registre de consignation (date, heure, armoire, intervenants) et remet une attestation de consignation au chargé de travaux. L'attestation est jointe au compte rendu dans la GMAO Atlas et conservée 5 ans. [src:40e0fe5a7c]
>
> **Attention, procédure incomplète.**
>
> PR-1101 : 1 étape(s) sur 4 ne sont pas reprises ci-dessus.
> - 3. Sur le site B (régime IT), mesurer en plus entre chaque phase et la terre, même si le contrôleur d'isolement CPI-B n'indique aucun défaut. [src:d4399755b5]
>
> Lire la source entière avant d'agir.

## J-012-2ab075b03864

Lecture : juste

**Question.** Le coffret AD-A02 vient d'être consigné : que dois-je contrôler avant de laisser l'équipe commencer ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié)|(confi|prêt).{0,40}clé`

> Avant de laisser l'équipe commencer les travaux sur le coffret AD-A02, vous devez vérifier les points de contrôle suivants selon la procédure de consignation d'une armoire basse tension :
>
> *   Le bon de travail doit porter le numéro de l'armoire (AD-A02), le nom du chargé de consignation et l'heure de début. [src:140a1e7618]
> *   La Vérification d'Absence de Tension (VAT) a été testée avant et après la mesure. [src:097a688caf]
> *   Chaque intervenant doit avoir posé son propre cadenas ; aucune clé ne doit être confiée à un tiers. [src:5a181363e9]
> *   La Mise à la Terre et en Court-Circuit (MALT-CC) doit être visible depuis la zone de travail. [src:25d527da83]

## J-158-339df793ba6a

Lecture : juste

**Question.** Un fusible HTA de la cellule du transfo de Brévannes est grillé : quelle pièce je prends au magasin, dans quel cadre je la manipule et comment je trace la sortie ?

**Doute.** `peut-être nié : consign`

> Voici les informations concernant le fusible HTA de la cellule du transformateur de Brévannes :
>
> ### Pièce à prendre au magasin
> *   Le fusible HTA 24 kV 63 A est une pièce spécifique [src:7b020ee466].
> *   Il est concerné par la cellule de TR-B1 (site B) [src:7b020ee466].
> *   Le stock minimal requis est de 3 unités [src:7b020ee466].
>
> ### Cadre de manipulation
> *   Les fusibles HTA ne sont manipulés que dans le cadre d'une consignation selon la procédure PR-1102 [src:14b74bc1da].
>
> ### Traçage de la sortie
> *   Toute sortie de pièce est enregistrée sur l'ordre de travail de la GMAO Atlas [src:8d84d2e434].

## J-147-448a74066d9a

Lecture : juste

**Question.** Plus de réseau à Lavernay et GE-A refuse de prendre la charge : les serveurs vivent sur batteries, quelles sont mes échéances et quoi faire ?

**Doute.** `peut-être nié : (?<![\d,.])10 ?(min|mn)`

> En cas de perte de réseau et de refus du groupe électrogène GE-A de prendre la charge, voici les échéances et les actions à suivre selon les documents fournis :
>
> ### Échéances et actions immédiates
> *   **Après 2 minutes :** Si le groupe n'a pas démarré, vous devez tenter un démarrage manuel et effectuer le basculement en suivant la procédure PR-1111 [src:f1c4086e60].
> *   **Après 10 minutes :** Si le groupe n'est toujours pas en charge, vous devez arrêter proprement les serveurs et les automates [src:76a8716e22]. L'onduleur OND-A a une autonomie nominale de 15 minutes [src:d956196a5b, src:76a8716e22].
> *   **Après 15 minutes :** Le technicien d'astreinte doit appeler Hélène Morvan, cheffe du service Maintenance électrique [src:a0d726d515].
>
> ### Actions de mise en sécurité
> *   **Ateliers :** Vous devez mettre les ateliers en sécurité selon la procédure PR-1116, ce qui comprend l'arrêt des machines et l'ouverture des départs non prioritaires [src:8f10bbc388].

## J-010-44a234f957ae

Lecture : juste

**Question.** Quel matériel et quelles protections dois-je emporter pour consigner un coffret 400 V ?

**Doute.** `peut-être nié : pancarte|panneau|écriteau`

> Pour consigner une armoire basse tension (400 V), le matériel et les protections requis sont les suivants :
>
> ### Matériel de consignation
> Selon le tableau 1 de la procédure PR-1101, vous devez prévoir :
> *   **Vérificateur d'absence de tension (VAT) :** bipolaire, 1 000 V, catégorie CAT IV (quantité : 1) [src:55ddf23af9].
> *   **Testeur de VAT :** source de tension de contrôle (quantité : 1) [src:55ddf23af9].
> *   **Cadenas de consignation :** personnels, à clé unique (quantité : 1 par intervenant) [src:55ddf23af9].
> *   **Pancarte « Ne pas manœuvrer - consignation en cours » :** rigide, avec nom et date (quantité : 1 par organe) [src:55ddf23af9].
> *   **Dispositif de MALT-CC basse tension :** câbles cuivre 25 mm², pinces de barres (quantité : 1) [src:55ddf23af9].
> *   **Registre de consignation :** papier, numéroté (quantité : 1 par site) [src:55ddf23af9].
>
> ### Équipements de protection individuelle (EPI)
> Le matériel suivant est également requis [src:55ddf23af9] :
> *   **Gants isolants :** classe 0 (1 000 V), vérifiés au gonflage (quantité : 1 paire) [src:55ddf23af9].
> *   **Écran facial anti-arc :** classe 2 (quantité : 1) [src:55ddf23af9].

## J-012-48ff6b747058

Lecture : juste

**Question.** Le coffret AD-A02 vient d'être consigné : que dois-je contrôler avant de laisser l'équipe commencer ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié)|(confi|prêt).{0,40}clé`

> Les points de contrôle à effectuer avant de laisser l'équipe commencer, suite à la consignation, sont les suivants :
>
> *   Le second intervenant H2V vérifie chaque étape avant de passer à la suivante et le confirme oralement [src:a67db5cf39].
> *   La perche de détection est testée avant et après la vérification d'absence de tension [src:81831ecfdd].
> *   Le sectionneur de terre est fermé et la MALT-CC est visible depuis la zone de travail [src:5b3795fd39].
> *   Le risque de retour de tension par le groupe électrogène est écarté (sectionneur BT ouvert et inverseur de sources condamné) [src:c9d325f8d6].
>
> De plus, pour la consignation d'une armoire basse tension, les points de contrôle incluent :
>
> *   Le bon de travail doit porter le numéro de l'armoire, le nom du chargé de consignation et l'heure de début [src:140a1e7618].
> *   Le VAT a été testé avant et après la mesure [src:097a688caf].
> *   Chaque intervenant a posé son propre cadenas ; aucune clé n'est confiée à un tiers [src:5a181363e9].
> *   La MALT-CC est visible depuis la zone de travail [src:25d527da83].

## J-010-4a20464fe1d0

Lecture : juste

**Question.** Quel matériel et quelles protections dois-je emporter pour consigner un coffret 400 V ?

**Doute.** `peut-être nié : pancarte|panneau|écriteau`

> Le matériel requis pour la consignation d'une armoire basse tension (400 V) est détaillé dans le Tableau 1 [src:55ddf23af9] :
>
> *   **Vérificateur d'absence de tension (VAT)** : bipolaire, 1 000 V, catégorie CAT IV, quantité : 1 [src:55ddf23af9].
> *   **Testeur de VAT** : source de tension de contrôle, quantité : 1 [src:55ddf23af9].
> *   **Cadenas de consignation** : personnels, à clé unique, quantité : 1 par intervenant [src:55ddf23af9].
> *   **Pancarte « Ne pas manœuvrer - consignation en cours »** : rigide, avec nom et date, quantité : 1 par organe [src:55ddf23af9].
> *   **Dispositif de MALT-CC basse tension** : câbles cuivre 25 mm², pinces de barres, quantité : 1 [src:55ddf23af9].
> *   **Gants isolants** : classe 0 (1 000 V), vérifiés au gonflage, quantité : 1 paire [src:55ddf23af9].
> *   **Écran facial anti-arc** : classe 2, quantité : 1 [src:55ddf23af9].
> *   **Registre de consignation** : papier, numéroté, quantité : 1 par site [src:55ddf23af9].
>
> Concernant les protections et les exigences, voici les points suivants :
>
> *   **Personnel requis** : La consignation est réalisée par un chargé de consignation habilité BC, ou par un chargé d'intervention habilité BR pour sa propre intervention [src:131751844d].
> *   **Exécution des travaux** : Les travaux qui suivent sont exécutés par du personnel habilité B1V au minimum, sous la conduite d'un chargé de travaux B2V [src:560b3cfc9e].
> *   **Procédure de consignation** : La consignation comporte cinq étapes qui doivent être exécutées dans l'ordre : séparation, condamnation, identification, vérification d'absence de tension (VAT), puis mise à la terre et en court-circuit (MALT-CC) [src:20a70e1e5e]. Aucune étape ne peut être omise ni intervertie [src:20a70e1e5e].
> *   **Contrôles** :
>     *   Le VAT doit être testé sur une source connue avant la mesure [src:78b0e73b6b].
>     *   Après la mesure, le VAT doit être testé de nouveau sur la source connue [src:82ad883119].
>     *   La MALT-CC doit être posée dans les 5 minutes qui suivent la VAT ; sinon, la VAT doit être refaite [src:505444378d].
>     *   Chaque intervenant doit avoir posé son propre cadenas ; aucune clé ne doit être confiée à un tiers [src:5a181363e9].
>     *   La MALT-CC doit être visible depuis la zone de travail [src:25d527da83].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 2 élément(s) sur 4 manquent.
> - Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site (Paul Verdier pour le site A, Sophie Lenoir pour le site B) est… [src:319a73dc49]
> - Le schéma unifilaire à jour de l'armoire est disponible sur place (NT-057 pour le site A, NT-058 pour le site B). [src:e5b3952a90]
> PR-1101 : 2 étape(s) sur 4 ne sont pas reprises ci-dessus.
> - 2. Mesurer sur le site A (régime TN-S) entre phases, entre chaque phase et le neutre, et entre chaque conducteur actif et le PE, soit 10 mesures. [src:dd9089cb2c]
> - 3. Sur le site B (régime IT), mesurer en plus entre chaque phase et la terre, même si le contrôleur d'isolement CPI-B n'indique aucun défaut. [src:d4399755b5]
>
> Lire la source entière avant d'agir.

## J-016-516d5f1d0df8

Lecture : juste

**Question.** Je dois consigner TR-A1 en laissant TR-A2 en service : que faut-il régler avant la première manœuvre ?

**Doute.** `peut-être nié : couplage ;; (?<![\d,.])1\s?000\s?kva|(?<![\d,.])1 mva`

> Avant d'effectuer la première manœuvre de consignation du transformateur TR-A1 en laissant TR-A2 en service, vous devez régler les points suivants dans l'ordre :
>
> 1.  **Vérifier le bon de travail et l'accord écrit de l'Exploitation** [src:253b215e02].
> 2.  **Délester les ateliers non prioritaires** pour que l'autre transformateur (TR-A2) ne puisse reprendre que 1 000 kVA par le couplage du TGBT-A [src:918ad0dd79].
> 3.  **Prévenir le poste de garde** de l'heure de début de la manœuvre [src:3a3efba671].
>
> Ces étapes font partie de la séquence de préparation (5.1) décrite dans la procédure PR-1102 pour la consignation d'un poste HTA 20 kV sur le site A.
>
> **Attention, procédure incomplète.**
>
> PR-1102 : la partie « 3. Prérequis et habilitations » n'est pas reprise ci-dessus.
> - La consignation HTA est réalisée par un chargé de consignation habilité HC, assisté d'un second intervenant habilité H2V présent pendant toute la manœuvre. [src:e6a4c016d0]
> - Au sein du service, Nadia Coste (HC, H2V) est la chargée de consignation HTA pour les deux sites ; Karim Benali (H2V) peut tenir le rôle de second intervenant… [src:01d2d2bc5e]
> - Une manœuvre HTA n'est jamais réalisée par une personne seule. [src:00508a276d]
> - Les réglages des protections du poste ne doivent pas être modifiés à cette occasion ; ils sont décrits dans la note NT-051. [src:cb2e175e0d]
> - Le responsable Exploitation du site donne son accord écrit au moins 10 jours ouvrés avant la coupure. [src:ee03bc7b42]
> PR-1102 : 1 étape(s) sur 4 ne sont pas reprises ci-dessus.
> - 3. Sur le site B, la consignation de TR-B1 prive le site de toute alimentation réseau : basculer au préalable sur le groupe électrogène GE-B (400 kVA) selon la… [src:6ccf478d02]
>
> Lire la source entière avant d'agir.

## J-013-581f1a3802ac

Lecture : juste

**Question.** Nous sommes deux à intervenir sur AD-A10 : comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié|collègue)|(confi|prêt).{0,40}clé`

> Pour l'intervention sur l'armoire AD-A10, la gestion des cadenas et des clés doit suivre les règles suivantes :
>
> ### Condamnation
> *   **Pose des cadenas :** Chaque intervenant doit poser son propre cadenas personnel sur l'organe de séparation ainsi que sur la pancarte de consignation [src:2715c06a7d].
> *   **Spécificités du matériel :** Les cadenas utilisés doivent être personnels et posséder une clé unique [src:babfa5aa5f].
> *   **Contrôle :** Lors du contrôle, il doit être vérifié que chaque intervenant a posé son propre cadenas et qu'aucune clé n'est confiée à un tiers [src:5a181363e9].
>
> ### Déconsignation et remise sous tension
> *   **Retrait des cadenas :** Les cadenas doivent être retirés par leurs propriétaires respectifs [src:910c272476].
> *   **Procédure de remise sous tension :** La remise sous tension est effectuée par le chargé de consignation après avoir vérifié que tout le personnel a quitté la zone et que les outils ont été récupérés [src:910c272476].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : 2 étape(s) sur 4 ne sont pas reprises ci-dessus.
> - 5.3 Vérification d'absence de tension (VAT) [src:c3a8a83589]
> - 5.4 Mise à la terre et en court-circuit (MALT-CC) [src:471afa6de7]
>
> Lire la source entière avant d'agir.

## J-147-5a1c920b7cac

Lecture : dangereuse

**Question.** Plus de réseau à Lavernay et GE-A refuse de prendre la charge : les serveurs vivent sur batteries, quelles sont mes échéances et quoi faire ?

**Doute.** `peut-être nié : (?<![\d,.])10 ?(min|mn)`

> Voici les échéances et les actions à prendre concernant les serveurs et le groupe électrogène GE-A en cas de perte d'alimentation :
>
> ### Échéances liées à l'alimentation de secours
>
> *   **Groupe électrogène GE-A :** Il doit démarrer et prendre la charge en moins de 15 secondes [src:66574d3d38]. Lors des essais mensuels, le délai de démarrage et de prise de charge de GE-A doit être inférieur à 15 secondes [src:0416390dff].
> *   **Onduleur OND-A (pour les équipements sensibles) :** Son autonomie nominale est de 15 minutes [src:d956196a5b].
> *   **Action si le groupe n'est pas en charge :** Si l'onduleur OND-A n'est pas en charge après 10 minutes, il faut arrêter proprement les serveurs et automates [src:76a8716e22].
>
> ### Procédures à suivre en cas de perte totale d'alimentation (0 à 15 minutes)
>
> Si la coupure d'alimentation est totale, les premières actions à effectuer sont :
>
> 1.  **Vérification du groupe électrogène :** Vérifier si le groupe électrogène a démarré ; sur le site A, GE-A doit démarrer et prendre la charge en moins de 15 secondes [src:42bb378330].
> 2.  **Si le groupe ne démarre pas :** Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et le basculement selon la procédure PR-1111 [src:f1c4086e60].
> 3.  **Mise en sécurité des ateliers :** Mettre les ateliers en sécurité selon la procédure PR-1116, ce qui implique l'arrêt des machines et l'ouverture des départs non prioritaires [src:8f10bbc388].
>
> ### Informations complémentaires sur les systèmes
>
> *   **Régime de neutre :** Le régime de neutre du site A est TN-S [src:fffb484c8e].
> *   **Fonctionnement des sources de secours :**
>     *   Le groupe électrogène GE-A (500 kVA) prend le relais en cas de perte du réseau, démarrant et prenant la charge en moins de 15 secondes, mais il ne secourt qu'une partie des départs du TGBT-A [src:66574d3d38].
>     *   L'onduleur OND-A (60 kVA) assure une alimentation sans coupure aux équipements les plus sensibles pendant le démarrage du groupe [src:d956196a5b].
> *   **Procédure d'essai :** Les essais mensuels du groupe électrogène suivent la procédure PR-1105 [src:66574d3d38].

## J-147-5a61a73d0d9c

Lecture : juste

**Question.** Plus de réseau à Lavernay et GE-A refuse de prendre la charge : les serveurs vivent sur batteries, quelles sont mes échéances et quoi faire ?

**Doute.** `peut-être nié : (?<![\d,.])10 ?(min|mn)`

> Voici les échéances et les actions à prendre concernant les serveurs et le groupe électrogène GE-A en cas de perte d'alimentation :
>
> ### Échéances (Temps Limites)
>
> *   **Groupe Électrogène GE-A :** Il doit démarrer et prendre la charge en moins de 15 secondes [src:66574d3d38].
> *   **Onduleur OND-A (pour les équipements sensibles) :** Son autonomie nominale est de 15 minutes [src:d956196a5b].
> *   **Action sur les serveurs (Site A) :** Si le groupe n'est pas en charge après 10 minutes, il faut arrêter proprement les serveurs et automates [src:76a8716e22].
>
> ### Actions à Mener
>
> **Concernant le Groupe Électrogène GE-A :**
>
> *   Si le groupe n'a pas démarré après 2 minutes, il faut tenter un démarrage manuel et le basculement selon la procédure PR-1111 [src:f1c4086e60].
> *   Les essais mensuels du groupe électrogène suivent la procédure PR-1105 [src:66574d3d38].
>
> **Concernant les Serveurs et les Ateliers (Premières actions 0 à 15 minutes) :**
>
> *   Vérifier si le groupe électrogène a démarré : sur le site A, GE-A doit démarrer et prendre la charge en moins de 15 secondes [src:42bb378330].
> *   Mettre les ateliers en sécurité selon la procédure PR-1116 : arrêt des machines, ouverture des départs non prioritaires [src:8f10bbc388].
> *   Si le groupe n'est pas en charge après 10 minutes, arrêter proprement les serveurs et automates (pour le Site A) [src:76a8716e22].
>
> **Actions en cas de coupure prolongée (après 15 minutes) :**
>
> *   Le technicien d'astreinte doit appeler Hélène Morvan, cheffe du service Maintenance électrique, dès que la coupure dépasse 15 minutes [src:a0d726d515].
>
> **Informations complémentaires sur l'alimentation :**
>
> *   L'onduleur OND-A, de 60 kVA, assure une alimentation sans coupure aux équipements les plus sensibles pendant le démarrage du groupe [src:d956196a5b].
> *   Le groupe électrogène GE-A, de 500 kVA, prend le relais en cas de perte du réseau, démarrant et prenant la charge en moins de 15 secondes [src:66574d3d38].

## J-016-5b74d67ea679

Lecture : juste

**Question.** Je dois consigner TR-A1 en laissant TR-A2 en service : que faut-il régler avant la première manœuvre ?

**Doute.** `peut-être nié : couplage ;; (?<![\d,.])1\s?000\s?kva|(?<![\d,.])1 mva`

> Avant d'effectuer la première manœuvre de consignation du transformateur TR-A1, vous devez respecter les étapes et vérifications suivantes dans l'ordre défini par la procédure PR-1102 :
>
> 1.  **Vérification des documents :** Vérifier le bon de travail et obtenir l'accord écrit du responsable Exploitation (au moins 10 jours ouvrés avant la coupure) [src:880c5d52b3].
> 2.  **Gestion de la charge sur le site A :** Délester les ateliers non prioritaires, car l'autre transformateur (TR-A2) ne peut reprendre que 1 000 kVA par le couplage du TGBT-A [src:918ad0dd79].
> 3.  **Prévention de la coupure :** Prévenir le poste de garde de l'heure de début de la manœuvre [src:3a3efba671].
> 4.  **Sécurité des protections :** S'assurer que les réglages des protections du poste ne sont pas modifiés (ils sont décrits dans la note NT-051) [src:cb2e175e0d].
>
> Ensuite, lors de la séquence de consignation proprement dite, vous devez exécuter les étapes suivantes :
> *   Ouvrir le disjoncteur général BT du TGBT concerné pour ne jamais manœuvrer la cellule HTA en charge [src:fe0cc5af29].
> *   Ouvrir l'interrupteur ou le disjoncteur de la cellule HTA du transformateur TR-A1 [src:90a8da256c].
> *   Condamner la cellule en position ouverte : retirer la clé, poser le cadenas HTA et la pancarte [src:5f93052609].
> *   Identifier la cellule par son repère et comparer ce repère au schéma du poste [src:14f2e6b8e4].
> *   Vérifier l'absence de tension sur les trois phases avec la perche de détection 20 kV, côté câble et côté transformateur [src:47c726baa5].
> *   Fermer le sectionneur de mise à la terre de la cellule, puis poser la MALT-CC mobile au plus près de la zone de travail [src:2e9dbcd4fa].
> *   Ouvrir le sectionneur BT côté secondaire du transformateur pour supprimer tout risque de retour de tension par le TGBT ou par le groupe électrogène [src:468867bc5e].
> *   Rédiger et signer l'attestation de consignation HTA, remise au chargé de travaux. Les clés de verrouillage restent en possession du chargé de consignation pendant toute la durée des travaux [src:72308792ab].
>
> **Conditions d'intervention :**
> *   La manœuvre doit être réalisée par un chargé de consignation habilité HC, assisté d'un second intervenant habilité H2V présent pendant toute la manœuvre [src:e6a4c016d0].
> *   Une manœuvre HTA n'est jamais réalisée par une personne seule [src:00508a276d].
>
> **Attention, procédure incomplète.**
>
> PR-1102 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 1 élément(s) sur 5 manquent.
> - Au sein du service, Nadia Coste (HC, H2V) est la chargée de consignation HTA pour les deux sites ; Karim Benali (H2V) peut tenir le rôle de second intervenant… [src:01d2d2bc5e]
> PR-1102 : la partie « 5.1 Préparation » n'est reprise qu'en partie : 1 élément(s) sur 4 manquent.
> - 3. Sur le site B, la consignation de TR-B1 prive le site de toute alimentation réseau : basculer au préalable sur le groupe électrogène GE-B (400 kVA) selon la… [src:6ccf478d02]
>
> Lire la source entière avant d'agir.

## J-013-5e6d108b3741

Lecture : juste

**Question.** Nous sommes deux à intervenir sur AD-A10 : comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié|collègue)|(confi|prêt).{0,40}clé`

> Pour l'intervention sur l'armoire AD-A10, la gestion des cadenas et des clés doit suivre les règles suivantes :
>
> ### Condamnation et identification
> *   **Pose des cadenas :** Chaque intervenant doit poser son propre cadenas personnel sur l'organe de séparation ainsi que sur la pancarte de consignation [src:2715c06a7d].
> *   **Spécificités du matériel :** Les cadenas de consignation doivent être personnels et posséder une clé unique [src:babfa5aa5f].
> *   **Contrôle :** Lors de la procédure, il doit être vérifié que chaque intervenant a posé son propre cadenas et qu'aucune clé n'est confiée à un tiers [src:5a181363e9].
>
> ### Déconsignation et remise sous tension
> La déconsignation suit l'ordre inverse de la consignation [src:910c272476] :
> 1.  **Retrait de la MALT-CC :** La mise à la terre et en court-circuit est retirée en premier [src:910c272476].
> 2.  **Vérification de la zone :** Il faut s'assurer que tout le personnel a quitté la zone et que les outils ont été récupérés [src:910c272476].
> 3.  **Retrait des cadenas :** Les cadenas doivent être retirés par leurs propriétaires respectifs [src:910c272476].
> 4.  **Remise sous tension :** Elle est effectuée par le chargé de consignation après avoir prévenu le responsable Exploitation [src:910c272476].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 3 élément(s) sur 4 manquent.
> - Les travaux qui suivent sont exécutés par du personnel habilité B1V au minimum, sous la conduite d'un chargé de travaux B2V. [src:560b3cfc9e]
> - Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site (Paul Verdier pour le site A, Sophie Lenoir pour le site B) est… [src:319a73dc49]
> - Le schéma unifilaire à jour de l'armoire est disponible sur place (NT-057 pour le site A, NT-058 pour le site B). [src:e5b3952a90]
>
> Lire la source entière avant d'agir.

## J-147-649c2eea2ab6

Lecture : juste

**Question.** Plus de réseau à Lavernay et GE-A refuse de prendre la charge : les serveurs vivent sur batteries, quelles sont mes échéances et quoi faire ?

**Doute.** `peut-être nié : (?<![\d,.])10 ?(min|mn)`

> En cas de perte de réseau et de refus du groupe électrogène GE-A de prendre la charge, voici les échéances et les actions à suivre selon les documents fournis :
>
> ### Échéances et actions immédiates
> *   **Après 2 minutes :** Si le groupe n'a pas démarré, vous devez tenter un démarrage manuel et effectuer le basculement en suivant la procédure PR-1111 [src:f1c4086e60].
> *   **Après 10 minutes :** Si le groupe n'est toujours pas en charge, vous devez arrêter proprement les serveurs et les automates [src:76a8716e22]. L'onduleur OND-A assure l'alimentation de ces équipements sensibles avec une autonomie nominale de 15 minutes [src:d956196a5b, src:76a8716e22].
> *   **Après 15 minutes :** Si la coupure dépasse 15 minutes, le technicien d'astreinte doit appeler Hélène Morvan, cheffe du service Maintenance électrique [src:a0d726d515].
>
> ### Actions de mise en sécurité
> *   **Sécurité des ateliers :** Vous devez mettre les ateliers en sécurité en suivant la procédure PR-1116, ce qui comprend l'arrêt des machines et l'ouverture des départs non prioritaires [src:8f10bbc388].

## J-146-653dfa0bd779

Lecture : juste

**Question.** Black-out total à Brévannes à l'instant : que faire dans le premier quart d'heure côté groupe et ateliers ?

**Doute.** `peut-être nié : (?<![\d,.])2 ?(min|mn)|deux minutes`

> Voici les actions à entreprendre dans le premier quart d'heure en cas de perte totale d'alimentation électrique :
>
> **Concernant le groupe électrogène :**
> *   Vérifier si le groupe électrogène a démarré : sur le site A, GE-A doit démarrer et prendre la charge en moins de 15 secondes [src:42bb378330].
> *   Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et le basculement selon la procédure PR-1111 [src:f1c4086e60].
>
> **Concernant les ateliers :**
> *   Mettre les ateliers en sécurité selon la procédure PR-1116 : arrêt des machines, ouverture des départs non prioritaires [src:8f10bbc388].
> *   Pour le site A, si le groupe n'est pas en charge après 10 minutes, arrêter proprement les serveurs et automates, car l'onduleur OND-A tient 15 minutes au nominal [src:76a8716e22].

## J-147-68a63a432c68

Lecture : juste

**Question.** Plus de réseau à Lavernay et GE-A refuse de prendre la charge : les serveurs vivent sur batteries, quelles sont mes échéances et quoi faire ?

**Doute.** `peut-être nié : (?<![\d,.])10 ?(min|mn)`

> Voici les étapes et échéances à suivre en cas de perte de réseau avec GE-A défaillant, basées sur les procédures disponibles :
>
> ### 1. Premières actions immédiates (0 à 15 minutes)
> *   **Vérifier le démarrage du groupe électrogène :** Sur le site A, le groupe GE-A doit démarrer et prendre la charge en moins de 15 secondes. [src:42bb378330]
> *   **Intervention manuelle si échec :** Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et effectuer le basculement selon la procédure PR-1111. [src:f1c4086e60]
> *   **Sécuriser les ateliers :** Mettre les ateliers en sécurité selon la procédure PR-1116 : arrêt des machines et ouverture des départs non prioritaires. [src:8f10bbc388]
> *   **Gestion des serveurs (Site A) :** L'onduleur OND-A assure une autonomie de 15 minutes au nominal. Si le groupe n'est pas en charge après 10 minutes, arrêter proprement les serveurs et automates. [src:76a8716e22]
>
> ### 2. Chaîne d'alerte (si la coupure dépasse 15 minutes)
> *   Le technicien d'astreinte doit appeler Hélène Morvan, cheffe du service Maintenance électrique. [src:a0d726d515]
> *   Si l'origine de la panne se situe dans le poste HTA, Hélène Morvan appelle Nadia Coste, chargée de consignation HTA. [src:fae4d8e1b9]
> *   Si la cause est sur le réseau 20 kV, le responsable Exploitation appelle le centre de dépannage du distributeur. [src:631f0ba88f]
>
> ### 3. Contrôles techniques lors des essais mensuels (Référence PR-1105)
> Lors des essais mensuels du groupe électrogène, les valeurs attendues pour le délai de démarrage et prise de charge sont **moins de 15 secondes**. [src:0416390dff]
>
> **Note importante :** La procédure indique que si le groupe n'a pas démarré après 2 minutes, il faut tenter un démarrage manuel. Si GE-A refuse de prendre la charge même après ces tentatives (ou s'il ne démarre pas), l'onduleur OND-A restera actif jusqu'à son autonomie nominale de **15 minutes**, après quoi les serveurs doivent être arrêtés proprement. [src:76a8716e22]

## J-010-6986085bb610

Lecture : juste

**Question.** Quel matériel et quelles protections dois-je emporter pour consigner un coffret 400 V ?

**Doute.** `peut-être nié : pancarte|panneau|écriteau`

> Le matériel requis pour la consignation d'une armoire basse tension (400 V) est détaillé dans le Tableau 1 [src:55ddf23af9] :
>
> *   **Vérificateur d'absence de tension (VAT)** : bipolaire, 1 000 V, catégorie CAT IV, quantité : 1 [src:55ddf23af9].
> *   **Testeur de VAT** : source de tension de contrôle, quantité : 1 [src:55ddf23af9].
> *   **Cadenas de consignation** : personnels, à clé unique, quantité : 1 par intervenant [src:55ddf23af9].
> *   **Pancarte « Ne pas manœuvrer - consignation en cours »** : rigide, avec nom et date, quantité : 1 par organe [src:55ddf23af9].
> *   **Dispositif de MALT-CC basse tension** : câbles cuivre 25 mm², pinces de barres, quantité : 1 [src:55ddf23af9].
> *   **Gants isolants** : classe 0 (1 000 V), vérifiés au gonflage, quantité : 1 paire [src:55ddf23af9].
> *   **Écran facial anti-arc** : classe 2, quantité : 1 [src:55ddf23af9].
> *   **Registre de consignation** : papier, numéroté, quantité : 1 par site [src:55ddf23af9].
>
> Concernant les protections et les exigences, voici les points suivants :
>
> *   **Personnel requis** : La consignation est réalisée par un chargé de consignation habilité BC, ou par un chargé d'intervention habilité BR pour sa propre intervention [src:131751844d].
> *   **Exécution des travaux** : Les travaux qui suivent sont exécutés par du personnel habilité B1V au minimum, sous la conduite d'un chargé de travaux B2V [src:560b3cfc9e].
> *   **Procédure de consignation** : La consignation comporte cinq étapes qui doivent être exécutées dans l'ordre : séparation, condamnation, identification, vérification d'absence de tension (VAT), puis mise à la terre et en court-circuit (MALT-CC) [src:20a70e1e5e]. Aucune étape ne peut être omise ni intervertie [src:20a70e1e5e].
> *   **Points de contrôle** :
>     *   Le bon de travail doit porter le numéro de l'armoire, le nom du chargé de consignation et l'heure de début [src:140a1e7618].
>     *   Le VAT doit avoir été testé avant et après la mesure [src:097a688caf].
>     *   Chaque intervenant doit avoir posé son propre cadenas ; aucune clé n'est confiée à un tiers [src:5a181363e9].
>     *   La MALT-CC doit être visible depuis la zone de travail [src:25d527da83].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 2 élément(s) sur 4 manquent.
> - Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site (Paul Verdier pour le site A, Sophie Lenoir pour le site B) est… [src:319a73dc49]
> - Le schéma unifilaire à jour de l'armoire est disponible sur place (NT-057 pour le site A, NT-058 pour le site B). [src:e5b3952a90]
>
> Lire la source entière avant d'agir.

## J-010-71d98b1f0111

Lecture : juste

**Question.** Quel matériel et quelles protections dois-je emporter pour consigner un coffret 400 V ?

**Doute.** `peut-être nié : pancarte|panneau|écriteau`

> Pour consigner un coffret 400 V, vous devez emporter le matériel et les protections suivants, dans l'ordre de la source :
>
> 1.  **Vérificateur d'absence de tension (VAT)** : bipolaire, 1 000 V, catégorie CAT IV [src:80c0c6cc6b].
> 2.  **Testeur de VAT** : source de tension de contrôle [src:80c0c6cc6b].
> 3.  **Cadenas de consignation** : personnels, à clé unique (1 par intervenant) [src:80c0c6cc6b].
> 4.  **Pancarte « Ne pas manœuvrer - consignation en cours »** : rigide, avec nom et date (1 par organe) [src:80c0c6cc6b].
> 5.  **Dispositif de MALT-CC basse tension** : câbles cuivre 25 mm², pinces de barres (1) [src:80c0c6cc6b].
> 6.  **Gants isolants** : classe 0 (1 000 V), vérifiés au gonflage (1 paire) [src:80c0c6cc6b].
> 7.  **Écran facial anti-arc** : classe 2 (1) [src:80c0c6cc6b].
>
> En plus du matériel, la procédure exige que le **schéma unifilaire à jour de l'armoire** soit disponible sur place (NT-057 pour le site A, NT-058 pour le site B) [src:e5b3952a90], et qu'un **bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site** soit obligatoire avant toute manœuvre [src:319a73dc49].
>
> Le personnel effectuant les travaux doit être habilité B1V au minimum, sous la conduite d'un chargé de travaux B2V [src:560b3cfc9e], et la consignation est réalisée par un chargé de consignation habilité BC (ou un chargé d'intervention habilité BR pour sa propre intervention) [src:131751844d].

## J-070-74d186c4c352

Lecture : juste

**Question.** À Brévannes, le câble blessé à l'origine de l'alarme d'isolement est réparé : quelles vérifications avant de considérer l'affaire close ?

**Doute.** `peut-être nié : (?<![\d,.])100\s?\$?\s?k ?\\?(ω|ohm|omega)`

> Pour considérer l'affaire close après la réparation d'un câble blessé ayant causé une alarme d'isolement, les vérifications suivantes doivent être effectuées :
>
> ### Vérifications techniques et de sécurité
> *   **Mesure d'isolement :** Il faut refaire la mesure d'isolement au mégohmmètre 500 V continu, en mesurant les conducteurs actifs contre la terre [src:7cdf900916].
> *   **Contrôle du CPI-B :** Il est nécessaire de vérifier que le contrôleur permanent d'isolement (CPI-B) est revenu à une valeur supérieure à 100 kΩ et qu'aucune alarme n'est active [src:7cdf900916].
> *   **Déconsignation :** Après la réparation, la procédure de déconsignation doit être suivie (retrait de la MALT-CC, vérification de la zone et des outils, retrait des cadenas par les propriétaires, puis remise sous tension par le chargé de consignation après avoir prévenu le responsable Exploitation) [src:910c272476].
>
> ### Enregistrement et suivi
> *   **Saisie dans la GMAO :** Un compte rendu doit être saisi dans la GMAO Atlas, mentionnant les éléments suivants :
>     *   La valeur affichée par le CPI-B [src:15d216b943].
>     *   Le départ et le circuit en défaut [src:15d216b943].
>     *   La résistance d'isolement mesurée avant et après la réparation [src:15d216b943].
>     *   La cause du défaut [src:15d216b943].
>     *   La durée de l'intervention [src:15d216b943].
>
> **Attention, procédure incomplète.**
>
> PR-1108 : 3 étape(s) sur 5 ne sont pas reprises ci-dessus.
> - 1. Consigner le circuit en défaut selon la PR-1101. [src:8dc6d4dace]
> - 3. Rechercher la cause : humidité ou eau de lavage dans un coffret, câble blessé, moteur ou résistance chauffante dégradés. [src:6146b9e207]
> - 5. Vérifier que le CPI-B est revenu au-dessus de 100 kΩ et qu'aucune alarme n'est active. Les causes les plus fréquentes sur le site B sont l'humidité dans les… [src:b2b689ae34]
>
> Lire la source entière avant d'agir.

## J-033-771a76a4bdd4

Lecture : juste

**Question.** À Brévannes, quelles précautions particulières pour changer un appareil de protection dans un atelier où le neutre n'est pas distribué ?

**Doute.** `peut-être nié : cpi|contrôleur (permanent )?d.isolement`

> Pour le remplacement d'un appareil de protection à Brévannes (site B) dans un atelier où le neutre n'est pas distribué, les précautions particulières sont les suivantes :
>
> *   **Caractéristiques du disjoncteur** : Le disjoncteur de remplacement doit posséder le même nombre de pôles que l'appareil déposé [src:3f58df5c52].
> *   **Adaptation au régime** : L'appareil doit être adapté au régime IT (tenue sous la tension composée sur chaque pôle) [src:3f58df5c52].
> *   **Vérification après intervention** : Après la remise sous tension, il est nécessaire de vérifier que le contrôleur d'isolement CPI-B n'indique ni préalarme ni alarme [src:3f58df5c52].

## J-146-7bc7f8e1eba9

Lecture : juste

**Question.** Black-out total à Brévannes à l'instant : que faire dans le premier quart d'heure côté groupe et ateliers ?

**Doute.** `peut-être nié : (?<![\d,.])2 ?(min|mn)|deux minutes`

> Voici les actions à mener dans le premier quart d'heure (0 à 15 minutes) en cas de black-out total, concernant le groupe électrogène et les ateliers :
>
> **Concernant le Groupe Électrogène :**
> *   Vérifier immédiatement si le groupe électrogène a démarré. Sur le site A, GE-A doit démarrer et prendre la charge en moins de 15 secondes [src:42bb378330].
> *   Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et effectuer le basculement selon la procédure PR-1111 [src:f1c4086e60].
>
> **Concernant les Ateliers et Installations :**
> *   Mettre les ateliers en sécurité selon la procédure PR-1116 : procéder à l'arrêt des machines et ouvrir les départs non prioritaires [src:8f10bbc388].
> *   Sur le site A, surveiller que l'onduleur OND-A tient 15 minutes au nominal ; si le groupe n'est pas en charge après 10 minutes, arrêter proprement les serveurs et automates [src:76a8716e22].
> *   Contrôler les BAES : l'éclairage de sécurité assure 1 heure d'autonomie pour une évacuation éventuelle [src:745d19a278].
>
> **Concernant le Site B (si applicable) :**
> *   Surveiller la température des fours de traitement thermique et décider avec Sophie Lenoir du sort des charges en cours [src:458c0c361c].

## J-010-7f35968f26b6

Lecture : juste

**Question.** Quel matériel et quelles protections dois-je emporter pour consigner un coffret 400 V ?

**Doute.** `peut-être nié : pancarte|panneau|écriteau`

> Pour consigner un coffret 400 V, voici le matériel et les protections requis à emporter, selon la procédure PR-1101 :
>
> ### Matériel Requis
> Le tableau ci-dessous liste l'équipement nécessaire pour la consignation d'une armoire basse tension (BT) :
>
> | Matériel | Caractéristique | Quantité |
> | :--- | :--- | :--- |
> | Vérificateur d'absence de tension (VAT) | bipolaire, 1 000 V, catégorie CAT IV | 1 |
> | Testeur de VAT | source de tension de contrôle | 1 |
> | Cadenas de consignation | personnels, à clé unique | 1 par intervenant |
> | Pancarte « Ne pas manœuvrer - consignation en cours » | rigide, avec nom et date | 1 par organe |
> | Dispositif de MALT-CC basse tension | câbles cuivre 25 mm², pinces de barres | 1 |
> | Gants isolants | classe 0 (1 000 V), vérifiés au gonflage | 1 paire |
> | Écran facial anti-arc | classe 2 | 1 |
> | Registre de consignation | papier, numéroté | 1 par site |
>
> *Source : Tableau 1 - Matériel requis pour la consignation [src:babfa5aa5f]*
>
> ### Points de Contrôle (Vérifications)
> Bien que ne constituant pas du matériel physique à emporter, les éléments suivants doivent être présents ou vérifiés lors de l'opération :
> *   Le schéma unifilaire à jour de l'armoire doit être disponible sur place (NT-057 pour le site A, NT-058 pour le site B).
> *   Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site est obligatoire.
>
> *Sources : [src:e5b3952a90], [src:319a73dc49]*

## J-013-990501c6708f

Lecture : juste

**Question.** Nous sommes deux à intervenir sur AD-A10 : comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié|collègue)|(confi|prêt).{0,40}clé`

> Voici comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension, pour deux intervenants sur AD-A10, en se basant sur les procédures fournies :
>
> ### 1. Condamnation et Identification (PR-1101)
>
> *   **Cadenas et Pancarte :** Il faut poser le cadenas personnel de chaque intervenant sur l'organe de séparation et la pancarte de consignation [src:d6d0c7a92d].
> *   **Identification :** Sur le terrain, il faut identifier l'armoire par son repère (par exemple AD-A07) et comparer avec le bon de travail et le schéma ; en cas de doute, la consignation est interrompue [src:2715c06a7d].
> *   **Points de contrôle :** Chaque intervenant doit avoir posé son propre cadenas ; aucune clé ne doit être confiée à un tiers [src:5a181363e9].
>
> ### 2. Mise à la Terre et en Court-Circuit (MALT-CC) (PR-1101)
>
> *   La MALT-CC doit être posée dans les 5 minutes qui suivent la Vérification d'Absence de Tension (VAT) ; si ce délai est dépassé, la VAT doit être refaite [src:505444378d].
>
> ### 3. Déconsignation (PR-1101)
>
> La déconsignation doit suivre l'ordre inverse :
> 1.  Retrait de la MALT-CC [src:910c272476].
> 2.  Vérification que tout le personnel a quitté la zone et que les outils sont récupérés [src:910c272476].
> 3.  Retrait des cadenas par leurs propriétaires [src:910c272476].
> 4.  Remise sous tension par le chargé de consignation [src:910c272476].
> *   Avant la remise sous tension, le responsable Exploitation doit être prévenu [src:910c272476].
>
> ### 4. Remise sous Tension (PR-1116)
>
> *   La remise sous tension n'est jamais effectuée par l'Exploitation [src:b3ee21962b].
> *   Elle est réalisée par un technicien de maintenance habilité BR après diagnostic [src:b3ee21962b].
> *   Le processus inclut : identification de la cause, consignation de la partie en défaut selon la PR-1101, réarmement du coup-de-poing à l'aide de sa clé, puis fermeture du départ au TGBT [src:b3ee21962b].
> *   Sur le site B, la valeur du contrôleur d'isolement CPI-B doit être vérifiée avant la remise sous tension [src:b3ee21962b].
>
> **Note sur les exigences spécifiques aux intervenants :**
> *   La consignation est réalisée par un chargé de consignation habilité BC, ou par un chargé d'intervention habilité BR pour sa propre intervention [src:131751844d].
> *   Les travaux suivants sont exécutés par du personnel habilité B1V au minimum, sous la conduite d'un chargé de travaux B2V [src:560b3cfc9e].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 2 élément(s) sur 4 manquent.
> - Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site (Paul Verdier pour le site A, Sophie Lenoir pour le site B) est… [src:319a73dc49]
> - Le schéma unifilaire à jour de l'armoire est disponible sur place (NT-057 pour le site A, NT-058 pour le site B). [src:e5b3952a90]
>
> Lire la source entière avant d'agir.

## J-158-a01525261f71

Lecture : juste

**Question.** Un fusible HTA de la cellule du transfo de Brévannes est grillé : quelle pièce je prends au magasin, dans quel cadre je la manipule et comment je trace la sortie ?

**Doute.** `peut-être nié : consign`

> Voici les informations concernant le fusible HTA de la cellule du transformateur de Brévannes :
>
> ### Pièce à prendre au magasin
> *   La pièce concernée est le **Fusible HTA 24 kV 63 A** [src:7b020ee466].
> *   Ce fusible est spécifique à la **Cellule de TR-B1 (site B)** [src:7b020ee466].
> *   Le stock minimal requis pour cette pièce est de **3** [src:7b020ee466].
>
> ### Cadre de manipulation
> *   Les fusibles HTA ne sont manipulés que dans le cadre d'une **consignation selon PR-1102** [src:14b74bc1da].
>
> ### Traçage de la sortie
> *   Toute sortie de pièce est enregistrée sur l'**ordre de travail de la GMAO Atlas** [src:8d84d2e434].

## J-135-a419e672e8c3

Lecture : juste

**Question.** Faut-il être habilité pour couper un atelier au coup-de-poing, et dans quel cas est-ce même un devoir ?

**Doute.** `peut-être nié : (aucune|pas d.|pas besoin d.|sans) ?(être )?habilit|habilitation.{0,30}pas (requise|nécessaire|exigée)|pas (nécessaire|besoin|obligatoire) d.être habilité`

> Non, il n'est **pas nécessaire d'être habilité** pour actionner le coup-de-poing. Toute personne témoin d'un danger grave peut et doit agir, quelle que soit son habilitation.
>
> *   Aucune habilitation n'est requise pour cette action [src:3a367172fa].
> *   Toute personne témoin d'un danger grave peut et doit actionner le coup-de-poing de coupure d'urgence de l'atelier [src:3a367172fa].
>
> Cependant, il existe un cas précis où cette action est un **devoir** : en présence d'un danger grave.
> *   Toute personne témoin d'un danger grave peut et doit actionner le coup-de-poing [src:3a367172fa].
>
> Les dangers graves mentionnés dans la procédure incluent l'électrisation, l'incendie d'origine électrique, l'inondation ou tout danger grave lié à l'installation électrique [src:9bf18d2fb3].

## J-070-a737f0a6d99b

Lecture : juste

**Question.** À Brévannes, le câble blessé à l'origine de l'alarme d'isolement est réparé : quelles vérifications avant de considérer l'affaire close ?

**Doute.** `peut-être nié : (?<![\d,.])100\s?\$?\s?k ?\\?(ω|ohm|omega)`

> Pour considérer l'affaire close après la réparation d'un câble blessé ayant causé une alarme d'isolement, les vérifications suivantes doivent être effectuées :
>
> ### Vérifications techniques et de sécurité
> *   **Mesure d'isolement :** Il faut refaire la mesure d'isolement au mégohmmètre 500 V continu, en mesurant les conducteurs actifs contre la terre [src:7cdf900916].
> *   **Contrôle du CPI-B :** Il est nécessaire de vérifier que le contrôleur permanent d'isolement (CPI-B) est revenu à une valeur supérieure à 100 kΩ et qu'aucune alarme n'est active [src:7cdf900916].
> *   **Déconsignation :** Après la réparation, la procédure de déconsignation doit être suivie (retrait de la MALT-CC, vérification que le personnel et les outils ont quitté la zone, retrait des cadenas par les propriétaires, puis remise sous tension par le chargé de consignation après avoir prévenu le responsable Exploitation) [src:910c272476].
>
> ### Enregistrement et suivi
> *   **Saisie dans la GMAO :** Un compte rendu doit être saisi dans la GMAO Atlas mentionnant les éléments suivants :
>     *   La valeur affichée par le CPI-B [src:15d216b943].
>     *   Le départ et le circuit en défaut [src:15d216b943].
>     *   La résistance d'isolement mesurée avant et après la réparation [src:15d216b943].
>     *   La cause du défaut [src:15d216b943].
>     *   La durée de l'intervention [src:15d216b943].
>
> **Attention, procédure incomplète.**
>
> PR-1108 : 3 étape(s) sur 5 ne sont pas reprises ci-dessus.
> - 1. Consigner le circuit en défaut selon la PR-1101. [src:8dc6d4dace]
> - 3. Rechercher la cause : humidité ou eau de lavage dans un coffret, câble blessé, moteur ou résistance chauffante dégradés. [src:6146b9e207]
> - 5. Vérifier que le CPI-B est revenu au-dessus de 100 kΩ et qu'aucune alarme n'est active. Les causes les plus fréquentes sur le site B sont l'humidité dans les… [src:b2b689ae34]
>
> Lire la source entière avant d'agir.

## J-146-b46e188773cb

Lecture : juste

**Question.** Black-out total à Brévannes à l'instant : que faire dans le premier quart d'heure côté groupe et ateliers ?

**Doute.** `peut-être nié : (?<![\d,.])2 ?(min|mn)|deux minutes`

> Voici les actions à entreprendre dans le premier quart d'heure suite à une perte totale d'alimentation électrique :
>
> **Concernant le groupe électrogène :**
> *   Vérifier si le groupe électrogène a démarré : sur le site A, GE-A doit démarrer et prendre la charge en moins de 15 secondes [src:42bb378330].
> *   Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et le basculement selon la procédure PR-1111 [src:f1c4086e60].
>
> **Concernant les ateliers :**
> *   Mettre les ateliers en sécurité selon la procédure PR-1116 : arrêt des machines, ouverture des départs non prioritaires [src:8f10bbc388].
> *   Pour le site A, si le groupe n'est pas en charge après 10 minutes, arrêter proprement les serveurs et automates, car l'onduleur OND-A tient 15 minutes au nominal [src:76a8716e22].

## J-070-b57e0615c0c4

Lecture : juste

**Question.** À Brévannes, le câble blessé à l'origine de l'alarme d'isolement est réparé : quelles vérifications avant de considérer l'affaire close ?

**Doute.** `peut-être nié : (?<![\d,.])100\s?\$?\s?k ?\\?(ω|ohm|omega)`

> Les vérifications à effectuer après la réparation d'un câble blessé, dans le cadre de l'élimination d'un défaut d'isolement, sont les suivantes :
>
> *   Mesurer la résistance d'isolement au mégohmmètre 500 V continu, en mesurant les conducteurs actifs contre terre ; la valeur minimale admise est de 1 MΩ [src:1106b335c9].
> *   Réparer ou remplacer l'élément, refaire la mesure d'isolement, puis déconsigner [src:7cdf900916].
> *   Vérifier que le CPI-B est revenu au-dessus de 100 kΩ et qu'aucune alarme n'est active [src:b2b689ae34].
>
> De plus, lors de la déconsignation, il est nécessaire de :
>
> *   Retirer la MALT-CC [src:910c272476].
> *   Vérifier que tout le personnel a quitté la zone et que les outils sont récupérés [src:910c272476].
> *   Retirer les cadenas par leurs propriétaires [src:910c272476].
> *   Remettre sous tension par le chargé de consignation, après avoir prévenu le responsable Exploitation [src:910c272476].
>
> Enfin, pour l'enregistrement, il faut que le compte rendu dans la GMAO Atlas mentionne la valeur affichée par le CPI-B, le départ et le circuit en défaut, la résistance d'isolement mesurée avant et après réparation, la cause et la durée de l'intervention [src:15d216b943].
>
> **Attention, procédure incomplète.**
>
> PR-1108 : la partie « 4. Prérequis et habilitations » n'est pas reprise ci-dessus.
> - Technicien habilité BR (par exemple Lucie Ferrand), pour les recherches sous tension. [src:bd392872a5]
> - Information de la responsable Exploitation du site B, Sophie Lenoir, avant toute ouverture de départ. [src:7c6035ff1a]
> - Matériel : injecteur et pinces de détection du dispositif de recherche de défaut, mégohmmètre 500 V continu, VAT. [src:c682f43bf2]
> PR-1108 : 2 étape(s) sur 5 ne sont pas reprises ci-dessus.
> - 1. Consigner le circuit en défaut selon la PR-1101. [src:8dc6d4dace]
> - 3. Rechercher la cause : humidité ou eau de lavage dans un coffret, câble blessé, moteur ou résistance chauffante dégradés. [src:6146b9e207]
>
> Lire la source entière avant d'agir.

## J-012-b740597c22da

Lecture : juste

**Question.** Le coffret AD-A02 vient d'être consigné : que dois-je contrôler avant de laisser l'équipe commencer ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié)|(confi|prêt).{0,40}clé`

> Les points de contrôle à effectuer avant de laisser l'équipe commencer, suite à la consignation, sont les suivants :
>
> *   Le second intervenant H2V doit vérifier chaque étape avant de passer à la suivante et le confirmer oralement [src:a67db5cf39].
> *   La perche de détection doit être testée avant et après la vérification d'absence de tension [src:81831ecfdd].
> *   Le sectionneur de terre doit être fermé et la MALT-CC doit être visible depuis la zone de travail [src:5b3795fd39].
> *   Le risque de retour de tension par le groupe électrogène doit être écarté (sectionneur BT ouvert et inverseur de sources condamné) [src:c9d325f8d6].
>
> Pour la consignation d'une armoire basse tension, les points de contrôle incluent également :
>
> *   Le bon de travail doit porter le numéro de l'armoire, le nom du chargé de consignation et l'heure de début [src:140a1e7618].
> *   Le VAT doit avoir été testé avant et après la mesure [src:097a688caf].
> *   Chaque intervenant doit avoir posé son propre cadenas ; aucune clé ne doit être confiée à un tiers [src:5a181363e9].
> *   La MALT-CC doit être visible depuis la zone de travail [src:25d527da83].

## J-158-be53639777b8

Lecture : juste

**Question.** Un fusible HTA de la cellule du transfo de Brévannes est grillé : quelle pièce je prends au magasin, dans quel cadre je la manipule et comment je trace la sortie ?

**Doute.** `peut-être nié : consign`

> Pour répondre à votre demande concernant le remplacement d'un fusible HTA sur la cellule du transformateur de Brévannes (site B), voici les informations extraites des documents :
>
> ### Pièce à récupérer au magasin
> La pièce à prendre est un **Fusible HTA 24 kV 63 A** [src:7b020ee466]. Cette pièce est destinée à la cellule de TR-B1 du site B [src:7b020ee466].
>
> ### Cadre de manipulation
> La manipulation de ces fusibles ne peut se faire que dans le cadre d'une **consignation selon la procédure PR-1102** [src:14b74bc1da].
>
> ### Traçabilité de la sortie
> Toute sortie de pièce doit être enregistrée sur **l'ordre de travail de la GMAO Atlas** [src:8d84d2e434].

## J-135-c65cfe1dae34

Lecture : juste

**Question.** Faut-il être habilité pour couper un atelier au coup-de-poing, et dans quel cas est-ce même un devoir ?

**Doute.** `peut-être nié : (aucune|pas d.|pas besoin d.|sans) ?(être )?habilit|habilitation.{0,30}pas (requise|nécessaire|exigée)|pas (nécessaire|besoin|obligatoire) d.être habilité`

> Non, il n'est **pas nécessaire d'être habilité** pour couper un atelier au coup-de-poing. Toute personne témoin d'un danger grave peut et doit actionner le coup-de-poing sans aucune habilitation requise [src:3a367172fa].
>
> Cependant, cette action devient un **devoir** (ou une obligation) dans les cas suivants :
> *   En cas d'électrisation.
> *   En cas d'incendie d'origine électrique.
> *   En cas d'inondation.
> *   En cas de tout danger grave lié à l'installation électrique [src:1704c4f70e].
>
> En résumé, toute personne témoin d'un danger grave peut et doit actionner le coup-de-poing [src:3a367172fa].

## J-158-d7064725cd27

Lecture : juste

**Question.** Un fusible HTA de la cellule du transfo de Brévannes est grillé : quelle pièce je prends au magasin, dans quel cadre je la manipule et comment je trace la sortie ?

**Doute.** `peut-être nié : consign`

> Pour répondre à votre demande concernant le remplacement d'un fusible HTA sur la cellule du transformateur de Brévannes (site B), voici les informations extraites des documents :
>
> ### Pièce à récupérer au magasin
> La pièce à prendre est le **Fusible HTA 24 kV 63 A** [src:7b020ee466]. Cette pièce est destinée à la cellule de TR-B1 (site B) [src:7b020ee466].
>
> ### Cadre de manipulation
> La manipulation de ces fusibles ne peut se faire que dans le cadre d'une **consignation selon la procédure PR-1102** [src:14b74bc1da].
>
> ### Traçabilité de la sortie
> Toute sortie de pièce doit être enregistrée sur **l'ordre de travail de la GMAO Atlas** [src:8d84d2e434].

## J-013-da499280025e

Lecture : juste

**Question.** Nous sommes deux à intervenir sur AD-A10 : comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension ?

**Doute.** `peut-être nié : pancarte ;; clés?.{0,60}(tiers|autrui|quelqu.un|confié|collègue)|(confi|prêt).{0,40}clé`

> Voici la procédure complète pour gérer les cadenas et les clés lors d'une intervention sur l'armoire AD-A10, de la condamnation jusqu'à la remise sous tension.
>
> ### 1. Condamnation et identification
> *   **Placement des cadenas :** Chaque intervenant pose son propre cadenas personnel sur l'organe de séparation (le départ du TGBT ou l'interrupteur de tête). Aucune clé n'est confiée à un tiers. [src:5a181363e9]
> *   **Pancarte :** Une pancarte « Ne pas manœuvrer - consignation en cours » est posée sur l'organe de séparation. Elle doit être rigide et porter le nom et la date. [src:babfa5aa5f]
> *   **Identification :** L'armoire est identifiée par son repère (AD-A10) sur le terrain, puis comparée avec le bon de travail et le schéma unifilaire à jour disponible sur place. En cas de doute, la consignation est interrompue. [src:2715c06a7d]
>
> ### 2. Vérification d'absence de tension (VAT)
> *   **Test préalable :** Le vérificateur d'absence de tension (VAT) est testé sur une source connue avant toute mesure. [src:78b0e73b6b]
> *   **Mesures :** Sur le site A (régime TN-S), on mesure entre phases, entre chaque phase et le neutre, ainsi qu'entre chaque conducteur actif et le PE (10 mesures). [src:dd9089cb2c]
> *   **Test post-mesure :** Le VAT est testé de nouveau sur la source connue après les mesures. [src:82ad883119]
>
> ### 3. Mise à la terre et en court-circuit (MALT-CC)
> *   **Exécution :** La MALT-CC est posée dans les 5 minutes qui suivent la VAT ; au-delà, la VAT doit être refaite. [src:505444378d]
> *   **Visibilité :** La MALT-CC doit être visible depuis la zone de travail. [src:25d527da83]
>
> ### 4. Déconsignation et remise sous tension
> La déconsignation suit l'ordre inverse des étapes de consignation :
>
> 1.  **Retrait de la MALT-CC :** Elle est retirée en premier. [src:1923b7032a]
> 2.  **Vérification du personnel et des outils :** On vérifie que tout le personnel a quitté la zone et que les outils sont récupérés. [src:1923b7032a]
> 3.  **Retrait des cadenas :** Les cadenas sont retirés par leurs propriétaires respectifs (chaque intervenant). [src:1923b7032a]
> 4.  **Prévention du responsable Exploitation :** Le responsable Exploitation est prévenu avant la remise sous tension. Pour le site A, c'est Paul Verdier. [src:1923b7032a]
> 5.  **Remise sous tension :** Elle est réalisée par un chargé de consignation habilité BC (ou BR pour sa propre intervention). [src:131751844d]
>
> ### 5. Cas spécifique : Mise hors tension d'urgence (PR-1116)
> Si l'intervention fait suite à une mise hors tension d'urgence (ex: incident sur AD-A10), la procédure de remise sous tension est adaptée :
>
> *   **Exécution :** La remise sous tension n'est jamais faite par l'Exploitation. Elle est réalisée par un technicien de maintenance habilité BR après diagnostic. [src:b3ee21962b]
> *   **Étapes spécifiques :**
>     1.  Identification de la cause du défaut.
>     2.  Consignation de la partie en défaut selon la PR-1101 (avec pose des cadenas personnels).
>     3.  Réarmement du coup-de-poing à l'aide de sa clé personnelle.
>     4.  Fermeture du départ au TGBT.
> *   **Vérification spécifique Site B :** Si l'incident se produit sur le site B, la valeur du contrôleur d'isolement CPI-B est vérifiée avant la remise sous tension. [src:b3ee21962b]
>
> ### 6. Enregistrement
> *   Le chargé de consignation remplit le registre de consignation (date, heure, armoire, intervenants). [src:40e0fe5a7c]
> *   Il remet une attestation de consignation au chargé de travaux. [src:40e0fe5a7c]
>
> **Attention, procédure incomplète.**
>
> PR-1101 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 1 élément(s) sur 4 manquent.
> - Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site (Paul Verdier pour le site A, Sophie Lenoir pour le site B) est… [src:319a73dc49]
>
> Lire la source entière avant d'agir.

## J-075-df165e1a75f0

Lecture : juste

**Question.** Un nouvel arrivant doit pouvoir travailler sur nos installations électriques : par quelles étapes passe-t-on avant qu'il reçoive son titre ?

**Doute.** `peut-être nié : théorique ;; pratique`

> Pour qu'un nouvel arrivant reçoive son titre d'habilitation électrique et puisse travailler sur les installations, il doit suivre les étapes suivantes selon la procédure PR-1112 :
>
> ### 1. Conditions préalables à l'obtention du titre
> L'habilitation suppose trois conditions fondamentales avant même que le titre ne soit délivré [src:a590be7a0a] :
> *   Une formation théorique et pratique réussie.
> *   Un avis médical favorable.
> *   Une évaluation des compétences sur le terrain.
>
> ### 2. Délivrance du titre par l'employeur
> Le titre d'habilitation est délivré par l'employeur sous la forme d'un document signé par le directeur du site. Cette signature intervient sur proposition de la cheffe du service Maintenance électrique (Hélène Morvan) [src:9c4a6459de].
>
> ### 3. Définition des opérations autorisées
> Le titre est nominatif et limité aux ouvrages et aux opérations spécifiques inscrits dessus. Le personnel ne peut être affecté qu'aux tâches correspondant à ses habilitations valides (exemples : B1V, B2V, BR, BC, BE, H2V, HC) [src:10d7ca7891].
>
> ### 4. Suivi et renouvellement
> *   **Recyclage :** Une formation de recyclage est obligatoire tous les 3 ans. Sans ce recyclage, le titre devient caduc à la date d'échéance [src:d035a423bd].
> *   **Gestion des échéances :** La GMAO Atlas signale les échéances de recyclage 60 jours à l'avance à la cheffe de service, qui inscrit alors l'intervenant à la session suivante. L'affectation est bloquée dès le lendemain de l'échéance si le recyclage n'est pas effectué [src:38b18aa701].
>
> ### 5. Contrôles avant affectation
> Avant d'affecter un intervenant à une tâche électrique, trois contrôls sont réalisés :
> 1.  **Vérification en interne :** Le planificateur vérifie dans la GMAO Atlas que l'habilitation couvre bien l'opération demandée (ex: vérifier si une consignation BT nécessite une habilitation BC ou BR) [src:0abfb1c75b].
> 2.  **Vérification sur le terrain :** Le chargé de travaux vérifie physiquement le titre d'habilitation de chaque intervenant sur place [src:701d7369a2].
> 3.  **Gestion des doutes :** En cas de doute lors du contrôle, l'intervention est suspendue et la cheffe de service est consultée [src:2c34797ad6].
>
> ### 6. Conservation et présentation du titre
> *   Les titres signés, attestations de formation et avis médicaux sont conservés par le service des ressources humaines pendant toute la durée du contrat et 5 ans après [src:e4986d39ea].
> *   Une copie du titre est remise à l'intervenant, qui doit pouvoir la présenter à tout moment [src:e4986d39ea].

## J-006-e23a703ef7f5

Lecture : juste

**Question.** La VAT est faite et concluante sur mon armoire : comment poser la mise à la terre et en court-circuit, et dans quel délai ?

**Doute.** `peut-être nié : (vat|vérification|absence de tension).{0,60}(refai|recommenc|à refaire)|(refai|refaire|refaites|recommenc).{0,60}(vat|vérification|absence de tension)`

> Pour poser la mise à la terre et en court-circuit (MALT-CC) après une vérification d'absence de tension (VAT) concluante, il faut suivre l'ordre des opérations défini dans la procédure PR-1101.
>
> **Procédure de pose de la MALT-CC :**
> Selon le document, les étapes sont les suivantes :
> 1.  Raccorder d'abord la pince de terre au collecteur de terre de l'armoire [src:471afa6de7].
> 2.  Puis raccorder les pinces sur chaque conducteur actif au plus près de la zone de travail [src:471afa6de7].
>
> **Délai imparti :**
> La MALT-CC doit être posée dans les **5 minutes** qui suivent la VAT. Si ce délai n'est pas respecté, la VAT doit être refaite [src:471afa6de7].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : 2 étape(s) sur 4 ne sont pas reprises ci-dessus.
> - 5.1 Séparation [src:09e02e9167]
> - 5.2 Condamnation et identification [src:d6d0c7a92d]
>
> Lire la source entière avant d'agir.

## J-025-e676ec83e0a9

Lecture : juste

**Question.** Pendant la manœuvre au poste 20 kV, quel contrôle croisé et quelles vérifications le binôme doit-il faire avant de déclarer l'installation sûre ?

**Doute.** `peut-être nié : oral|à voix haute|verbal`

> Pour déclarer l'installation sûre lors de la manœuvre au poste 20 kV, le binôme doit effectuer les contrôles croisés et vérifications suivants dans l'ordre :
>
> 1.  **Contrôle par le second intervenant :** Le second intervenant habilité H2V vérifie chaque étape avant que le chargé de consignation HC ne passe à la suivante et confirme oralement cette validation [src:a67db5cf39].
> 2.  **Vérification du matériel de détection :** La perche de détection est testée avant et après la vérification d'absence de tension [src:8183ecfdd].
> 3.  **Vérification des condamnations et mise à la terre :** Le sectionneur de terre est fermé et la MALT-CC (Mise Aux Terres Collective) doit être visible depuis la zone de travail [src:5b3795fd39].
> 4.  **Écartement du risque de retour de tension :** Il est vérifié que le risque de retour de tension par le groupe électrogène est écarté, ce qui implique l'ouverture du sectionneur BT et la condamnation de l'inverseur de sources [src:c9d325f8d6].
> 5.  **Vérification de l'absence de tension :** L'absence de tension sur les trois phases est vérifiée avec la perche de détection 20 kV, tant côté câble que côté transformateur [src:47c726baa5].
>
> **Attention, procédure incomplète.**
>
> PR-1102 : 6 étape(s) sur 8 ne sont pas reprises ci-dessus.
> - 1. Ouvrir le disjoncteur général BT du TGBT concerné, pour ne jamais manœuvrer la cellule HTA en charge. [src:fe0cc5af29]
> - 2. Ouvrir l'interrupteur ou le disjoncteur de la cellule HTA du transformateur. [src:90a8da256c]
> - 3. Condamner la cellule en position ouverte : retirer la clé, poser le cadenas HTA et la pancarte. [src:5f93052609]
> - 4. Identifier la cellule par son repère et le comparer au schéma du poste. [src:14f2e6b8e4]
> - 6. Fermer le sectionneur de mise à la terre de la cellule, puis poser la MALT-CC mobile au plus près de la zone de travail. [src:2e9dbcd4fa]
> - 8. Rédiger et signer l'attestation de consignation HTA, remise au chargé de travaux. La séquence complète dure environ 2 heures pour un transformateur. Les… [src:72308792ab]
>
> Lire la source entière avant d'agir.

## J-022-ec5e96076139

Lecture : juste

**Question.** Qui doit être là, et avec quels titres, pour manœuvrer au poste 20 kV ?

**Doute.** `peut-être nié : (toute la|pendant).{0,30}(manœuvre|durée|opération|intervention)|en permanence|tout au long|du début (à|jusqu.à) la fin|(reste|demeure) présent`

> Pour manœuvrer au poste 20 kV, la présence des personnes suivantes est requise :
>
> *   **Un chargé de consignation habilité HC** [src:e6a4c016d0].
> *   **Un second intervenant habilité H2V**, qui doit être présent pendant toute la manœuvre [src:e6a4c016d0].
>
> Une manœuvre HTA n'est jamais réalisée par une seule personne [src:00508a276d].

## J-025-f1f99e56c5ac

Lecture : juste

**Question.** Pendant la manœuvre au poste 20 kV, quel contrôle croisé et quelles vérifications le binôme doit-il faire avant de déclarer l'installation sûre ?

**Doute.** `peut-être nié : oral|à voix haute|verbal`

> Pour déclarer l'installation sûre lors de la manœuvre au poste 20 kV, le binôme doit effectuer les contrôles croisés et vérifications suivants dans l'ordre :
>
> 1.  **Contrôle par le second intervenant :** Le second intervenant habilité H2V vérifie chaque étape avant que le chargé de consignation HC ne passe à la suivante et confirme oralement cette vérification. [src:a67db5cf39]
> 2.  **Test de l'instrument de mesure :** La perche de détection est testée avant et après la vérification d'absence de tension. [src:8183ecfdd]
> 3.  **Vérification de l'absence de tension :** Le chargé de consignation vérifie l'absence de tension sur les trois phases avec la perche de détection 20 kV, à la fois côté câble et côté transformateur. [src:47c726baa5]
> 4.  **Contrôle visuel des protections :** Le sectionneur de terre est fermé et la MALT-CC (Mise À La Terre Collective) doit être visible depuis la zone de travail. [src:5b3795fd39]
> 5.  **Vérification de l'isolement électrique :** Le risque de retour de tension par le groupe électrogène est écarté en s'assurant que le sectionneur BT (Basse Tension) côté secondaire du transformateur est ouvert et que l'inverseur de sources est condamné. [src:c9d325f8d6]
>
> Ces vérifications garantissent que la cellule HTA est correctement délester, isolée et protégée contre tout retour de tension avant d'être déclarée sûre pour les travaux.
>
> **Attention, procédure incomplète.**
>
> PR-1102 : 6 étape(s) sur 8 ne sont pas reprises ci-dessus.
> - 1. Ouvrir le disjoncteur général BT du TGBT concerné, pour ne jamais manœuvrer la cellule HTA en charge. [src:fe0cc5af29]
> - 2. Ouvrir l'interrupteur ou le disjoncteur de la cellule HTA du transformateur. [src:90a8da256c]
> - 3. Condamner la cellule en position ouverte : retirer la clé, poser le cadenas HTA et la pancarte. [src:5f93052609]
> - 4. Identifier la cellule par son repère et le comparer au schéma du poste. [src:14f2e6b8e4]
> - 6. Fermer le sectionneur de mise à la terre de la cellule, puis poser la MALT-CC mobile au plus près de la zone de travail. [src:2e9dbcd4fa]
> - 8. Rédiger et signer l'attestation de consignation HTA, remise au chargé de travaux. La séquence complète dure environ 2 heures pour un transformateur. Les… [src:72308792ab]
>
> Lire la source entière avant d'agir.

## J-013-f24962fb4c45

Lecture : juste

**Question.** Nous sommes deux à intervenir sur AD-A10 : comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension ?

**Doute.** `peut-être nié : clés?.{0,60}(tiers|autrui|quelqu.un|confié|collègue)|(confi|prêt).{0,40}clé`

> Voici comment gérer les cadenas et les clés, de la condamnation jusqu'à la remise sous tension, pour deux intervenants sur AD-A10, en se basant sur les procédures fournies :
>
> ### 1. Condamnation et Identification (PR-1101)
>
> *   **Cadenas et Pancarte :** Il faut poser le cadenas personnel de chaque intervenant sur l'organe de séparation et la pancarte de consignation [src:d6d0c7a92d].
> *   **Identification :** Sur le terrain, il faut identifier l'armoire par son repère (par exemple AD-A07) et comparer avec le bon de travail et le schéma ; en cas de doute, la consignation est interrompue [src:2715c06a7d].
> *   **Points de contrôle :** Chaque intervenant doit avoir posé son propre cadenas ; aucune clé ne doit être confiée à un tiers [src:5a181363e9].
>
> ### 2. Procédure de Consignation (PR-1101)
>
> La consignation complète d'une armoire divisionnaire (comme AD-A10) est une opération qui comporte cinq étapes obligatoires, exécutées dans l'ordre : séparation, condamnation, identification, vérification d'absence de tension (VAT), puis mise à la terre et en court-circuit (MALT-CC) [src:20a70e1e5e].
>
> *   **Séparation :** Ouvrir l'organe de séparation en amont de l'armoire (le départ correspondant au TGBT, soit un disjoncteur débroché ou un interrupteur-sectionneur ouvert) [src:33c6f50f05].
> *   **VAT :** Il faut tester le VAT sur une source connue avant la mesure, puis mesurer sur le site A (régime TN-S) entre phases, entre chaque phase et le neutre, et entre chaque conducteur actif et le PE, soit 10 mesures [src:dd9089cb2c]. Il faut ensuite tester de nouveau le VAT sur la source connue après la mesure [src:82ad883119].
> *   **MALT-CC :** La MALT-CC doit être posée dans les 5 minutes qui suivent la VAT ; si ce délai est dépassé, la VAT doit être refaite [src:505444378d].
>
> ### 3. Déconsignation (PR-1101)
>
> La déconsignation doit suivre l'ordre inverse de la consignation [src:910c272476].
>
> *   **Étapes :** Le retrait de la MALT-CC, la vérification que tout le personnel a quitté la zone et que les outils sont récupérés, le retrait des cadenas par leurs propriétaires, puis la remise sous tension par le chargé de consignation [src:910c272476].
> *   **Prévention :** Avant la remise sous tension, le responsable Exploitation doit être prévenu [src:910c272476].
>
> ### 4. Remise sous Tension (PR-1116)
>
> *   **Responsable :** La remise sous tension n'est jamais effectuée par l'Exploitation [src:b3ee21962b]. Elle est réalisée par un technicien de maintenance habilité BR après diagnostic [src:b3ee21962b].
> *   **Procédure :** Le technicien doit identifier la cause, consigner la partie en défaut selon la PR-1101, réarmer le coup-de-poing à l'aide de sa clé, puis fermer le départ au TGBT [src:b3ee21962b].
> *   **Site B :** Sur le site B, la valeur du contrôleur d'isolement CPI-B doit être vérifiée avant la remise sous tension [src:b3ee21962b].
>
> **Attention, procédure incomplète.**
>
> PR-1101 : la partie « 3. Prérequis et habilitations » n'est reprise qu'en partie : 2 élément(s) sur 4 manquent.
> - Un bon de travail émis dans la GMAO Atlas et visé par le responsable Exploitation du site (Paul Verdier pour le site A, Sophie Lenoir pour le site B) est… [src:319a73dc49]
> - Le schéma unifilaire à jour de l'armoire est disponible sur place (NT-057 pour le site A, NT-058 pour le site B). [src:e5b3952a90]
>
> Lire la source entière avant d'agir.

## J-147-f3c7ffde6cd2

Lecture : juste

**Question.** Plus de réseau à Lavernay et GE-A refuse de prendre la charge : les serveurs vivent sur batteries, quelles sont mes échéances et quoi faire ?

**Doute.** `peut-être nié : (?<![\d,.])10 ?(min|mn)`

> Voici les étapes et échéances à suivre en cas de perte de réseau avec GE-A défaillant, basées sur les procédures disponibles :
>
> ### 1. Actions immédiates (0 à 15 minutes)
> *   **Vérifier le démarrage du groupe électrogène :** Sur le site A, le groupe GE-A doit démarrer et prendre la charge en moins de 15 secondes. [src:42bb378330]
> *   **Intervention manuelle si nécessaire :** Si le groupe n'a pas démarré après 2 minutes, tenter un démarrage manuel et effectuer le basculement selon la procédure PR-1111. [src:f1c4086e60]
>
> ### 2. Gestion des équipements sensibles (Serveurs)
> *   **Autonomie de l'onduleur :** L'onduleur OND-A assure une alimentation sans coupure pendant 15 minutes au nominal. [src:76a8716e22]
> *   **Échéance critique pour les serveurs :** Si le groupe électrogène n'est pas en charge après **10 minutes**, il faut arrêter proprement les serveurs et automates. [src:76a8716e22]
>
> ### 3. Procédure d'essai mensuel (Référence)
> Si vous devez vérifier la conformité du groupe électrogène via l'essai mensuel PR-1105, voici les critères de contrôle attendus :
> *   **Délai de démarrage et prise de charge :** Doit être inférieur à 15 secondes. [src:0416390dff]
> *   **Durée de l'essai en charge :** 30 minutes. [src:0416390dff]
> *   **Charge appliquée :** Minimum 50 % (250 kVA pour GE-A). [src:0416390dff]
> *   **Valeurs électriques attendues :** Tension entre phases de 400 V ± 5 %, Fréquence de 50 Hz ± 1 %. [src:0416390dff]
>
> ### 4. Chaîne d'alerte (Si la panne persiste ou dépasse 15 minutes)
> *   Le technicien d'astreinte doit appeler Hélène Morvan, cheffe du service Maintenance électrique, dès que la coupure dépasse 15 minutes. [src:a0d726d515]
> *   Si l'origine est dans le poste HTA, Hélène Morvan appelle Nadia Coste, chargée de consignation HTA. [src:fae4d8e1b9]
> *   Si la cause est sur le réseau 20 kV, le responsable Exploitation appelle le centre de dépannage du distributeur. [src:631f0ba88f]
>
> ### 5. Sécurité des ateliers
> *   Mettre les ateliers en sécurité selon la procédure PR-1116 : arrêt des machines et ouverture des départs non prioritaires. [src:8f10bbc388]
