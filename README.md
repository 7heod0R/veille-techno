# Collecte automatique de veille technologique

Le programme lit mes flux RSS, garde les articles qui contiennent mes mots-clés et les
ajoute dans `veille_ci_cd.xlsx` avec le statut **« À trier »**. Ensuite, c'est moi qui
trie (Retenu / Réserve / Rejeté) et qui écris les résumés.

Il fonctionne en 3 étapes :
**1. Lire les flux RSS → 2. Trier les articles → 3. Enregistrer dans l'Excel**

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `veille.py` | Le moteur : les 3 étapes de la collecte |
| `interface.py` | La fenêtre graphique (Tkinter) pour lancer la collecte sur mon PC |
| `mots_cles.txt` | Mes mots-clés (un par ligne ; `-` devant = sujet exclu) |
| `.github/workflows/veille.yml` | Le pipeline : lance `veille.py` chaque lundi sur GitHub |
| `veille_ci_cd.xlsx` | Ma base de données de veille |

## Deux façons de lancer la collecte

**Sur mon PC, avec la fenêtre :**
```
pip install feedparser openpyxl
python interface.py
```
Je modifie les mots-clés dans la fenêtre, je clique sur **Lancer la collecte**,
puis sur **Ouvrir l'Excel**. Les mots-clés sont enregistrés dans `mots_cles.txt`.
(L'Excel doit être fermé pendant la collecte.)

**Automatiquement sur GitHub :** chaque lundi, le workflow lance `python veille.py`
avec les mots-clés de `mots_cles.txt`. Si je les change sur mon PC, je dépose le
nouveau `mots_cles.txt` sur GitHub pour que le lancement du lundi les utilise aussi.

## Les règles de tri : `est_pertinent()`

1. On cherche dans le **titre et le résumé**.
2. Les **majuscules sont ignorées** (« DevOps » = « devops »).
3. On cherche des **mots entiers** : « test » est reconnu, mais pas dans « latest ».
4. Il faut **au moins 1 mot-clé**.
5. Exception : si l'article parle d'un **sujet exclu** (par exemple Copilot),
   il faut **au moins 2 mots-clés** pour le garder.

## Faire évoluer la veille

À chaque nouvelle phase de l'entonnoir, je change les mots-clés dans la fenêtre
(ou dans `mots_cles.txt`). Pour ajouter une source, je complète `SOURCES` en haut
de `veille.py`.
