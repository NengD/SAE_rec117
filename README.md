# SAE BUT3 — Navigateur vidéo rec117

Application Django de navigation non linéaire dans des interviews musicales.
Elle permet de parcourir les contenus par artiste, lieu, genre, question ou extrait,
avec des lectures YouTube et Vimeo.

## Présentation générale

Le projet rec117 propose un parcours de consultation différent d'une simple page
de vidéos. Une interview est considérée comme une playlist ordonnée d'extraits.
Chaque extrait peut répondre à une ou plusieurs questions et peut démarrer à
plusieurs timecodes, ce qui permet de passer d'une lecture linéaire à une lecture
transversale.

Deux personnes peuvent donc suivre des chemins différents :

- un visiteur peut lire tous les extraits d'une interview dans leur ordre ;
- un autre visiteur peut sélectionner une question puis voir les extraits associés
  provenant de plusieurs artistes ;
- un utilisateur connecté peut choisir YouTube ou Vimeo comme lecteur préféré.

Les données sont conservées dans une base SQLite locale. Les modèles Django
permettent de gérer séparément les artistes, les genres, les lieux, les interviews,
les extraits, les questions et les comptes utilisateurs.

## Équipe

- DESGRANGES Lucas
- DIAS Alexandre
- DRAME Zakharia
- SCHMIT Clément

## Fonctionnalités

- **Mode Lecture** : interview à la une, filtres par genre musical, lieu et artiste,
  ainsi que des carrousels des derniers extraits et interviews.
- **Carte mentale** : navigation entre artistes, interviews, extraits, questions,
  genres et lieux.
- **Fiches modales** : affichage des informations d'une interview ou d'un extrait
  sans rechargement de page, avec accès aux extraits voisins et aux mêmes questions.
- **Lecture vidéo** : intégration YouTube et Vimeo, avec sélection du lecteur préféré
  sur le profil utilisateur.
- **Questions et timecodes** : une même question peut être liée à plusieurs extraits,
  avec un moment de début dans chaque vidéo.
- **Filtres combinables** : liste des artistes, lieux et genres disponibles dans
  les vues publiques.
- **Navigation par playlist** : les extraits d'une interview sont ordonnés par
  `ordreSequence` afin de former une lecture complète.
- **Bifurcations contextuelles** : depuis une fiche, l'utilisateur peut consulter
  la suite de l'interview, retrouver la même question ailleurs ou ouvrir un extrait.
- **Administration réservée au personnel** : création, modification et suppression
  des interviews et extraits.
- **Préremplissage depuis une URL** : récupération au mieux du titre, de l'auteur,
  de la miniature, de la durée, de la description et de la date depuis YouTube ou Vimeo.
- **Comptes utilisateurs** : inscription, connexion, déconnexion et préférence de lecteur.
- **Administration Django** : gestion directe des données de référence et des comptes.
- **Interface responsive** : les pages publiques et les écrans d'administration
  s'adaptent aux écrans mobiles.

## Parcours utilisateur détaillé

### Mode Lecture

La page d'accueil affiche les données publiques suivantes :

- une interview « à la une », correspondant à la dernière interview dans l'ordre
  de son identifiant ;
- les entretiens récents ;
- les extraits récents ;
- les listes d'artistes, de genres musicaux et de lieux ;
- les fiches modales préchargées pour les interviews et les extraits.

Le nombre d'éléments affichés dans les carrousels est configurable par les comptes
staff depuis `/rec117/administration/configuration/`. La valeur par défaut est 10
et doit être comprise entre 1 et 50.

### Carte mentale

La carte mentale présente les relations entre les données :

- artiste → interviews → extraits ;
- question → extraits répondant à cette question ;
- genre musical → artistes associés ;
- lieu → interviews tournées dans ce lieu.

Chaque nœud important peut ouvrir une fiche ou lancer un extrait, selon le
comportement prévu par l'interface JavaScript.

### Comptes visiteurs

Tout visiteur peut consulter les pages publiques. Pour créer un compte standard :

1. ouvrir `/rec117/inscription/` ;
2. saisir un nom d'utilisateur et deux fois le mot de passe ;
3. valider le formulaire ;
4. l'utilisateur est connecté automatiquement ;
5. ouvrir `/rec117/profil/` pour choisir YouTube ou Vimeo.

Les comptes créés depuis cette page ne sont ni `staff` ni super-utilisateurs.
Ils ne peuvent donc pas modifier les contenus.

### Lecteur préféré

La préférence de lecteur est enregistrée dans le modèle `ProfilUtilisateur`.
Elle vaut `YOUTUBE` par défaut. Les utilisateurs peuvent la remplacer par `VIMEO`.
Les fiches vidéo utilisent cette préférence pour choisir le lecteur affiché.

Les URLs des deux plateformes sont conservées sur chaque extrait. Même si une
préférence est enregistrée, les données des deux plateformes peuvent rester
disponibles dans la fiche.

## Technologies

- Django 6.1.2
- Python 3.12 minimum
- SQLite via l'ORM Django
- Templates Django
- CSS et JavaScript sans framework
- API oEmbed YouTube/Vimeo
- Lecteurs intégrés YouTube et Vimeo
- Gestion des formulaires et des utilisateurs avec Django

## Prérequis

- Python 3.12 ou plus récent
- Une connexion Internet pour télécharger les dépendances et récupérer les métadonnées
  des vidéos lors du peuplement ou de l'ajout d'une URL
- Un navigateur moderne
- Les ports locaux disponibles pour lancer Django

Sous Windows, cocher **« Add python.exe to PATH »** lors de l'installation de Python.

## Installation et lancement

Depuis la racine du dépôt :

| Système | Commande |
| --- | --- |
| Windows | double-cliquer sur `lancer.bat` |
| Linux / macOS | `./lancer.sh` ou `bash lancer.sh` |

Les scripts réalisent automatiquement les étapes suivantes :

1. vérification de Python 3.12 ou supérieur ;
2. création ou réparation de l'environnement virtuel `.venv` ;
3. installation des dépendances de `requirements.txt` ;
4. exécution des migrations SQLite ;
5. peuplement de la base uniquement si aucune interview n'est présente ;
6. création du compte administrateur s'il n'existe aucun super-utilisateur ;
7. lancement du serveur sur `http://127.0.0.1:8000/` et ouverture du navigateur.

Pour arrêter le serveur : `Ctrl+C` dans le terminal ou fermer la fenêtre Windows.

Sous Linux, si le script n'est pas exécutable :

```bash
chmod +x lancer.sh
./lancer.sh
```

Si le port 8000 est déjà utilisé, modifier la variable `PORT` en haut de `lancer.sh`
ou de `lancer.bat`.

## Lancement manuel

Depuis la racine du dépôt :

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cd SaeProj
python manage.py migrate
python manage.py shell -c "from rec117 import peuplement_reel; peuplement_reel.run()"
python manage.py creer_admin
python manage.py runserver
```

Sous Windows, activer l'environnement virtuel avec
`.venv\Scripts\activate` puis exécuter les commandes suivantes depuis `SaeProj`.

Ouvrir ensuite `http://127.0.0.1:8000/`.

> **Attention :** `peuplement_reel.run()` supprime les contenus vidéos, les artistes,
> les lieux, les genres et les questions, puis recharge les données de démonstration
> (Rivkah, Gontard, 2 interviews et 8 extraits). Il recrée aussi les utilisateurs
> `admin / rec117` et `test / test`.

## Comptes de démonstration

| Compte | Mot de passe | Rôle |
| --- | --- | --- |
| `admin` | `rec117` | Administrateur / compte staff |
| `test` | `test` | Utilisateur standard |

Les identifiants sont créés par le peuplement ou la commande `creer_admin`.
Il est recommandé de changer le mot de passe administrateur avant toute mise en ligne.

Le compte standard `test` sert à vérifier la création d'un profil utilisateur,
la connexion et la modification de la préférence de lecteur. Il n'a pas accès à
l'administration rec117.

## Administration

La valeur effective par défaut est `False` :
`ADMINISTRATION_OUVERTE = False` dans `SaeProj/SaeProj/settings.py`.
Dans ce mode, seules les personnes dont le compte Django possède le statut `staff`
peuvent accéder aux fonctions d'ajout, modification ou suppression.

Cette distinction repose sur `staff_requis` pour les vues d'administration :

- lorsque `ADMINISTRATION_OUVERTE` vaut `True`, les vues peuvent être ouvertes ;
- lorsque la valeur vaut `False`, une personne non staff est redirigée vers
  `/rec117/administration/connexion/` ;
- les vues sensibles telles que la modification de la configuration sont en plus
  protégées directement par un contrôle `staff`.

Accès administrateur :

- interface rec117 : `/rec117/administration/`
- connexion : `/rec117/administration/connexion/`
- administration Django : `/admin/`

Depuis l'administration rec117, on peut ajouter une interview ou un extrait en
collant une URL YouTube ou Vimeo. Les métadonnées trouvées préremplissent les
champs disponibles. Les champs non trouvés doivent être complétés manuellement.
Les artistes, lieux, genres et questions peuvent être choisis dans les listes
ou créés depuis les formulaires.

### Ajouter une interview

1. se connecter avec un compte staff ;
2. ouvrir `/rec117/administration/` ;
3. choisir **Ajouter une interview** ;
4. coller une URL YouTube ou Vimeo afin de lancer la récupération des données ;
5. vérifier le titre, la miniature, la date et la description ;
6. choisir un artiste existant ou en créer un ;
7. choisir un lieu existant ou en créer un ;
8. ajouter éventuellement un genre au nouvel artiste ;
9. enregistrer l'interview.

Une interview ne contient pas directement la vidéo. Elle sert de conteneur à des
extraits ordonnés.

### Ajouter un extrait

1. ouvrir l'administration ;
2. choisir **Ajouter un extrait** ;
3. coller une URL YouTube ou Vimeo ;
4. vérifier le titre, la description, la miniature et la durée ;
5. sélectionner l'interview à laquelle l'extrait appartient ;
6. saisir l'ordre dans la playlist ou laisser Django le calculer à la suite ;
7. ajouter une ou plusieurs questions ;
8. saisir le timecode de début de chaque question ;
9. enregistrer l'extrait.

Le champ de durée accepte `253`, `4:13` ou `1:04:13`. Le champ de timecode accepte
également les secondes ou le format minutes:secondes.

### Modifier ou supprimer

Depuis la liste des interviews, chaque entretien expose ses extraits. Le personnel
staff peut modifier ou supprimer une interview ou un extrait depuis les actions
prévues dans l'administration rec117.

La suppression d'une interview entraîne celle de ses extraits, via la relation
`CASCADE` du modèle. La suppression d'un extrait supprime ses associations
`QuestionExtrait`, tandis que les questions elles-mêmes sont conservées.

### Alerte de doublon

Lors de l'ajout d'une URL déjà enregistrée, l'administration affiche un avertissement
avec les vidéos concernées. Cette vérification porte sur les champs `urlYoutube`
et `urlVimeo` des extraits.

Pour permettre une démonstration ouverte à tous, il est possible de définir
`ADMINISTRATION_OUVERTE = True` dans les paramètres, mais cette configuration
n'est pas recommandée pour un environnement en ligne.

## Pages disponibles

| URL | Page |
| --- | --- |
| `/` | Redirection vers `/rec117/` |
| `/rec117/` | Mode Lecture |
| `/rec117/home/` | Alias du Mode Lecture |
| `/mindmap/` | Redirection vers `/rec117/mindmap/` |
| `/rec117/mindmap/` | Carte mentale |
| `/rec117/connexion/` | Connexion utilisateur |
| `/rec117/inscription/` | Création d'un compte standard |
| `/rec117/profil/` | Préférence de lecteur pour un utilisateur connecté |
| `/rec117/administration/` | Administration des vidéos |
| `/rec117/administration/configuration/` | Réglage du nombre de contenus récents |
| `/rec117/administration/<interview\|extrait>/ajouter/` | Ajout ; `?url=...` préremplit le formulaire |
| `/rec117/administration/<interview\|extrait>/<id>/modifier/` | Modification |
| `/rec117/administration/<interview\|extrait>/<id>/supprimer/` | Suppression |
| `/admin/` | Interface Django d'administration |

## Tests

Depuis `SaeProj` :

```bash
python manage.py test rec117
```

Les tests réseau simulant YouTube et Vimeo permettent de lancer les tests sans
connexion Internet pour ces opérations.

### Mesurer la couverture

Le paquet `coverage` est déclaré dans `requirements.txt`. Après installation des
dépendances, les commandes suivantes peuvent être exécutées depuis `SaeProj` :

```bash
# Supprimer une ancienne mesure éventuelle
coverage erase

# Exécuter toute la suite des tests de l'application en mesurant son code
coverage run --source=rec117 manage.py test rec117

# Afficher un tableau avec les lignes non exécutées
coverage report -m

# Générer un rapport HTML consultable dans un navigateur
coverage html
```

Le rapport HTML est écrit dans `SaeProj/htmlcov/index.html`. Les fichiers
`.coverage`, `.coverage.*` et `htmlcov/` sont déjà ignorés par Git grâce à
`.gitignore`.

Pour afficher uniquement le pourcentage global sans le détail des lignes :

```bash
coverage report
```

L'exécution avec `coverage run` recrée les données instrumentées à partir de la
nouvelle suite. Avant une mesure finale, exécuter `coverage erase` puis
`coverage run` puis `coverage report -m`.

Exécution détaillée des vérifications principales :

```bash
cd SaeProj
python manage.py test rec117.tests.AnalyseUrlTests
python manage.py test rec117.tests.RecupererInfosTests
python manage.py test rec117.tests.AccueilNouveautesTests
python manage.py test rec117.tests.PageProfilTests
python manage.py test rec117.tests.PageAdministrationTests
```

Les tests couvrent notamment :

- les formats d'URL YouTube et Vimeo ;
- les réponses oEmbed simulées ;
- le comportement sans réseau ;
- les carrousels de nouveautés ;
- les profils utilisateurs ;
- le choix du lecteur préféré ;
- les protections staff ;
- les compteurs de requêtes des pages principales ;
- les fonctions d'administration en mode ouvert ou réservé.

Pour vérifier la configuration Django sans lancer le serveur :

```bash
cd SaeProj
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
```

## Peuplement et réinitialisation

Le script `peuplement_reel.py` construit une démonstration complète :

- 2 genres musicaux ;
- 2 artistes : Rivkah et Gontard ;
- 1 lieu : Supersonic Records, Paris, France ;
- 2 interviews ;
- 8 extraits ;
- des questions extraites des métadonnées ou des titres ;
- 2 comptes : admin staff et test utilisateur.

Lors du peuplement automatique, les scripts n'effectuent la création des données
que si aucune interview n'existe déjà. Ainsi, relancer `lancer.sh` ou `lancer.bat`
ne détruit pas une base déjà remplie.

L'appel direct à `peuplement_reel.run()` est destructeur : il supprime les extraits,
les interviews, les questions, les lieux, les artistes, les genres et tous les
utilisateurs non super-utilisateurs avant de recréer les données de démonstration.

Pour repartir d'une base entièrement neuve :

1. arrêter le serveur ;
2. sauvegarder `SaeProj/db.sqlite3` si nécessaire ;
3. supprimer `SaeProj/db.sqlite3` ;
4. relancer `lancer.sh`, `lancer.bat`, ou exécuter les commandes de migration ;
5. attendre la récupération des données et relancer l'application.

Le peuplement utilise des URLs réelles YouTube et Vimeo. La commande peut échouer
partiellement à récupérer les métadonnées si les services sont indisponibles,
mais elle tente de poursuivre avec les informations disponibles.

## Dépannage

### Python est introuvable

- sous Windows : réinstaller Python avec l'option **Add python.exe to PATH** ;
- sous Ubuntu/Debian : `sudo apt install python3 python3-venv` ;
- sous macOS : installer Python depuis python.org ou via Home Manager/Brew ;
- vérifier avec `python --version` ou `python3 --version`.

### Le script indique que Python 3.12 est requis

Les scripts refusent les versions antérieures parce que Django 6.1.2 est installé
avec cette version minimale dans l'environnement du projet. Installer une version
3.12 ou ultérieure compatible.

### Permission refusée sous Linux

```bash
chmod +x lancer.sh
bash lancer.sh
```

### Le port 8000 est occupé

Fermer le serveur actuellement lancé puis relancer le script. Sinon, modifier
`PORT=8000` dans `lancer.sh` ou `lancer.bat`.

### Erreur avec l'environnement virtuel

Le script Linux recrée `.venv` si son interprète Python est absent ou cassé.
Pour reconstruire l'environnement manuellement :

```bash
rm -rf .venv
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Sous Windows :

```bat
rmdir /s /q .venv
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Sous Linux, `rm -rf .venv` est une commande ciblée dans ce contexte. Vérifier
toujours le chemin avant une suppression manuelle.

### Une URL YouTube ou Vimeo ne préremplit rien

Vérifier que :

- l'URL est une URL publique reconnue ;
- l'accès Internet fonctionne ;
- la vidéo n'est pas privée ou supprimée ;
- YouTube/Vimeo répond à la requête oEmbed ;
- aucun proxy ou pare-feu ne bloque les téléchargements HTTPS.

Si les métadonnées ne peuvent pas être récupérées, remplir le formulaire
manuellement. Pour YouTube, une miniature peut être déduite directement à partir
de l'identifiant même sans oEmbed.

### Aucun administrateur ne peut se connecter

Exécuter depuis `SaeProj` :

```bash
python manage.py creer_admin
```

La commande ne fait rien lorsqu'un super-utilisateur existe déjà. Pour une base
dans laquelle l'administrateur existant a un autre mot de passe, utiliser
l'environnement Django shell :

```bash
python manage.py shell
```

Puis :

```python
from django.contrib.auth.models import User
u = User.objects.get(username="admin")
u.set_password("nouveau_mot_de_passe")
u.is_staff = True
u.is_superuser = True
u.save()
```

### L'accès à l'administration renvoie vers la connexion

Avec `ADMINISTRATION_OUVERTE = False`, il faut se connecter avec un compte ayant
`is_staff=True`. Le compte `test` est volontairement limité aux fonctions
utilisateur et ne donne pas accès à l'administration.

## Structure du projet

```text
SAE_rec117/
├── README.md
├── requirements.txt
├── lancer.sh / lancer.bat
├── annexe/
│   └── Manuel_utilisateur_rec117.pdf
└── SaeProj/
    ├── manage.py
    ├── db.sqlite3
    ├── SaeProj/
    │   ├── settings.py
    │   ├── urls.py
    │   └── wsgi.py / asgi.py
    └── rec117/
        ├── models.py
        ├── views.py / views_admin.py
        ├── forms.py
        ├── urls.py
        ├── infos_video.py
        ├── peuplement_reel.py
        ├── tests.py
        ├── management/commands/creer_admin.py
        ├── migrations/
        ├── templates/rec117/
        ├── static/rec117/
        └── templatetags/videos.py
```

## Modèle des contenus

Une `Interview` représente une playlist documentaire associée à un artiste et,
facultativement, à un lieu. Chaque `Extrait` appartient à une interview et possède
un numéro d'ordre. Les `QuestionExtrait` associent des questions aux extraits et
conservent leur timecode de départ.

Ce modèle permet une lecture linéaire de l'interview et une lecture transversale
entre les extraits répondant à une même question.

### Entités principales

| Modèle | Rôle |
| --- | --- |
| `Artiste` | Identité d'un artiste, associée à zéro ou plusieurs genres |
| `GenreMusical` | Catégorie musicale avec nom et couleur d'affichage |
| `Lieu` | Nom du lieu, ville et pays de tournage |
| `Interview` | Playlist associée à un artiste et optionnellement à un lieu |
| `Extrait` | Vidéo ordonnée appartenant à une interview |
| `Question` | Intitulé d'une question pouvant être posé dans plusieurs extraits |
| `QuestionExtrait` | Association question/extrait avec un timecode |
| `ProfilUtilisateur` | Préférence YouTube ou Vimeo liée à un compte Django |
| `ConfigurationSite` | Configuration du nombre d'éléments affichés dans les carrousels |

### Relations importantes

- un artiste peut avoir plusieurs interviews ;
- une interview appartient obligatoirement à un artiste ;
- une interview peut avoir plusieurs extraits ;
- un extrait appartient obligatoirement à une interview ;
- une question peut être associée à plusieurs extraits ;
- un extrait peut être associé à plusieurs questions ;
- la table intermédiaire `QuestionExtrait` conserve le timecode ;
- un utilisateur Django peut avoir un profil avec un lecteur préféré ;
- les genres sont associés aux artistes via une relation plusieurs-à-plusieurs.

### Contrainte d'ordre

Les extraits sont classés automatiquement par `ordreSequence`. Le couple
(`interview`, `ordreSequence`) est unique, ce qui empêche deux extraits d'avoir
le même numéro dans une même interview.

Si aucun ordre n'est fourni lors de la création d'un extrait, le formulaire
calcule le numéro suivant. La durée totale d'une interview peut être obtenue
comme la somme des durées de ses extraits.

### Administration Django

L'interface `/admin/` permet notamment de gérer :

- les artistes ;
- les genres ;
- les lieux ;
- les questions ;
- les comptes Django ;
- les permissions et statuts staff ;
- les profils utilisateur ;
- la configuration du site.

L'administration rec117 est conçue pour les opérations courantes sur les interviews
et les extraits, avec préremplissage depuis les plateformes vidéo.

## Architecture technique

### Backend

Le projet contient un projet Django `SaeProj` et une application Django `rec117`.

- `SaeProj/settings.py` contient la configuration Django et SQLite ;
- `SaeProj/urls.py` déclare les routes principales ;
- `rec117/urls.py` déclare les routes publiques et d'administration ;
- `rec117/models.py` décrit les modèles de données ;
- `rec117/views.py` contient les vues publiques ;
- `rec117/views_admin.py` contient les vues d'administration ;
- `rec117/forms.py` contient les formulaires et les formsets ;
- `rec117/infos_video.py` récupère les métadonnées YouTube/Vimeo ;
- `peuplement_reel.py` initialise les données de démonstration ;
- `tests.py` contient les tests Django.

### Frontend

Le HTML est produit avec les templates Django. Les fichiers statiques contiennent :

- `common.css` : mise en forme commune ;
- `home.css` : accueil ;
- `mindmap.css` : carte mentale ;
- `modal.css` : fiches vidéo ;
- `admin.css` : comptes et administration ;
- `profil.css` : page du profil ;
- `home.js` : interactions de l'accueil ;
- `mindmap.js` : logique de carte mentale ;
- `modal.js` : ouverture et navigation des fiches ;
- `utils.js` : fonctions communes ;
- `data.js` : données injectées dans l'interface.

### Récupération des métadonnées

Le module `infos_video` reconnaît :

- les liens `youtu.be` ;
- les liens YouTube standard ;
- les liens `youtube.com/shorts` ;
- les liens `youtube.com/embed` ;
- les liens Vimeo standard ;
- les liens Vimeo avec hash privé ;
- les liens `player.vimeo.com`.

Pour YouTube, l'application combine le résultat oEmbed et les données disponibles
dans la page. Pour Vimeo, l'oEmbed fournit notamment le titre, l'auteur, la durée,
la description, la miniature et la date.

Toutes les informations sont récupérées « au mieux ». L'utilisateur peut compléter
les champs absents. En cas d'erreur, aucun champ n'est inventé à partir d'une clé
d'API inexistante.

### Sécurité des accès

Par défaut, la configuration réserve l'administration rec117 aux comptes staff.
Les comptes visiteurs peuvent s'inscrire, se connecter et modifier leur préférence
de lecteur, mais ne peuvent pas modifier les contenus.

Pour mettre en production, plusieurs adaptations restent nécessaires :

- remplacer `SECRET_KEY` ;
- désactiver `DEBUG` ;
- définir correctement `ALLOWED_HOSTS` ;
- utiliser HTTPS ;
- remplacer la base SQLite si l'application doit supporter une forte concurrence ;
- restaurer des sauvegardes régulières ;
- changer les mots de passe de démonstration ;
- revoir `ADMINISTRATION_OUVERTE` ;
- ajouter des paramètres d'environnement pour les secrets.
 
 
