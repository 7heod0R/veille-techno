# Collecte automatique de veille technologique

Le programme lit mes flux RSS, garde les articles qui contiennent mes mots-clés et les
ajoute dans mon **Google Sheets « Veille technologique – BDD »** avec le statut
**« À trier »**. Ensuite, c'est moi qui trie (Retenu / Réserve / Rejeté) et qui écris les
résumés, directement dans le tableau, depuis n'importe quel ordinateur.

Il fonctionne en 3 étapes :
**1. Lire les flux RSS → 2. Trier les articles → 3. Enregistrer dans le tableau**

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `veille.py` | Le moteur : les 3 étapes de la collecte |
| `interface.py` | La fenêtre graphique (Tkinter) pour lancer la collecte sur mon PC |
| `mots_cles.txt` | Mes mots-clés (un par ligne ; `-` devant = sujet exclu) |
| `.github/workflows/veille.yml` | Le pipeline : lance `veille.py` chaque jour sur GitHub |

## La clé d'accès du robot

Le programme écrit dans Google Sheets avec un **compte de service** Google (un compte
« robot »). Sa clé est un fichier JSON qui ne doit **jamais** être envoyé sur GitHub :

- **sur GitHub Actions**, la clé est rangée dans le secret `GOOGLE_CREDENTIALS`
  (Settings → Secrets and variables → Actions) ;
- **sur mon PC**, la clé est dans le fichier `cle_google.json`, à côté de `veille.py`.
  Ce fichier est listé dans `.gitignore`, donc Git ne l'envoie jamais.

Le Google Sheets est partagé avec l'adresse e-mail du compte de service, en tant
qu'« Éditeur », et avec personne d'autre.

Le workflow n'a que le droit de **lire** le dépôt (`permissions: contents: read`) :
il n'a pas besoin d'y écrire, puisque les articles vont dans Google Sheets.

## Deux façons de lancer la collecte

**Automatiquement sur GitHub :** tous les jours à 6h17 (UTC), ou avec le bouton
**Run workflow** de l'onglet Actions.

**Sur mon PC, avec la fenêtre :**
```
pip install feedparser gspread
python interface.py
```
Je modifie les mots-clés dans la fenêtre, je clique sur **Lancer la collecte**,
puis sur **Ouvrir le tableau**. Les mots-clés sont enregistrés dans `mots_cles.txt` :
je dépose le nouveau fichier sur GitHub pour que le lancement automatique les utilise aussi.

## Les règles de tri : `est_pertinent()`

0. On ignore les articles de **plus de 14 jours** (`JOURS_MAX`).
1. On cherche dans le **titre et le début du résumé** (300 caractères, `LONGUEUR_RESUME`) :
   certains flux, comme le Kubernetes Blog, mettent l'article entier dans le résumé.
2. Les **majuscules sont ignorées** (« DevOps » = « devops »).
3. On cherche des **mots entiers** : « test » est reconnu, mais pas dans « latest ».
4. Il faut **au moins 1 mot-clé**.
5. Exception : si l'article parle d'un **sujet exclu** (par exemple Copilot),
   il faut **au moins 2 mots-clés** pour le garder.

Les textes venus des flux passent par `proteger()` : un titre qui commencerait par `=`, `+`,
`-` ou `@` reçoit une apostrophe devant, il reste du texte et n'est jamais exécuté comme une formule.

## Le tableau Google Sheets

- **Mobile** : vue courte pour le téléphone (statut, article cliquable, date), calculée
  automatiquement depuis l'onglet Veille, sans les articles « Rejeté ».
- **Veille** : la base complète. Colonnes A à P : Statut, Article, Source, Date, Lien, Résumé,
  Niveau, Phase prévue, Lu ?, Notes, Langue, Date des faits, Mot-clé, ID, Ajouté par, Score.
- **Planning** : nombre d'articles retenus et en réserve par phase.
- **Mode d'emploi** : la légende des statuts et des onglets.

## Faire évoluer la veille

À chaque nouvelle phase de l'entonnoir, je change les mots-clés dans la fenêtre
(ou dans `mots_cles.txt`). Pour ajouter une source, je complète `SOURCES` en haut
de `veille.py`. Pour récupérer un Excel (pour le BTS) : dans Google Sheets,
Fichier → Télécharger → Microsoft Excel (.xlsx).
