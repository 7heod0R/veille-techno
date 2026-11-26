"""
Moteur de collecte pour ma veille technologique.

Les 3 étapes (les mêmes que sur le schéma de l'interface) :
  1. lire les flux RSS de mes sources ;
  2. trier : ignorer les doublons et les articles sans mes mots-clés ;
  3. enregistrer les articles gardés dans mon Google Sheets (statut « À trier »).

Utilisable de deux façons :
  - python veille.py     -> automatique (GitHub Actions, chaque jour)
  - python interface.py  -> fenêtre graphique sur mon PC
"""

import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

import feedparser
import gspread

DOSSIER = Path(__file__).parent
FICHIER_MOTS_CLES = DOSSIER / "mots_cles.txt"

# Mon Google Sheets « Veille technologique – BDD » (l'identifiant est dans son adresse)
ID_GOOGLE_SHEET = "180iNoKH82LkWPb3yjsU5dTcCs0lPa8eVLZPwO3OezTA"
ADRESSE_GOOGLE_SHEET = f"https://docs.google.com/spreadsheets/d/{ID_GOOGLE_SHEET}/edit"

# La clé d'accès du robot (compte de service Google). Elle n'est JAMAIS sur GitHub :
#   - sur GitHub Actions : dans le secret GOOGLE_CREDENTIALS ;
#   - sur mon PC : dans le fichier cle_google.json (ignoré par Git).
FICHIER_CLE = DOSSIER / "cle_google.json"

# Les mêmes sources que dans mon Feedly
SOURCES = {
    "InfoQ": "https://feed.infoq.com/Devops/news/",
    "GitHub Changelog": "https://github.blog/changelog/feed/",
    "CNCF": "https://www.cncf.io/feed/",
    "Kubernetes Blog": "https://kubernetes.io/feed.xml",
    # Copier l'adresse du flux depuis Feedly (clic sur la source > paramètres) :
    # "DevSecOps Documentation": "https://...",
}

# Réglages du tri
JOURS_MAX = 14              # on ignore les articles de plus de 14 jours (marge si un lancement est manqué)
LONGUEUR_RESUME = 300       # certains flux mettent l'article entier : on ne garde que le début

# Colonnes du tableau (comptées à partir de 0 : A = 0, E = 4, L = 11)
COL_ARTICLE, COL_LIEN = 1, 4      # B = Article, E = Lien
PREMIERE_LIGNE = 2          # ligne 1 = en-têtes, les articles commencent à la ligne 2


# ---------------------------------------------------------------------------
# Mots-clés : lus et écrits dans mots_cles.txt
#   une ligne = un mot-clé ; une ligne qui commence par « - » = sujet exclu
# ---------------------------------------------------------------------------

def charger_mots_cles():
    """Renvoie (mots_cles, mots_exclus) lus dans mots_cles.txt."""
    lignes = FICHIER_MOTS_CLES.read_text(encoding="utf-8").splitlines()
    lignes = [l.strip().lower() for l in lignes if l.strip()]
    mots_cles = [l for l in lignes if not l.startswith("-")]
    mots_exclus = [l[1:].strip() for l in lignes if l.startswith("-")]
    return mots_cles, mots_exclus


def enregistrer_mots_cles(mots_cles, mots_exclus):
    lignes = mots_cles + ["-" + mot for mot in mots_exclus]
    FICHIER_MOTS_CLES.write_text("\n".join(lignes) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Décider si un article est pertinent
# ---------------------------------------------------------------------------

def contient_mot(texte, mot):
    """Vrai si `mot` apparaît comme un mot entier (« test » mais pas « latest »)."""
    return re.search(r"\b" + re.escape(mot) + r"\b", texte) is not None


def est_recent(article):
    """Vrai si l'article date de moins de JOURS_MAX jours (ou s'il n'a pas de date)."""
    date = article.get("published_parsed") or article.get("updated_parsed")
    return date is None or datetime(*date[:6]) >= datetime.now() - timedelta(days=JOURS_MAX)


def debut_du_resume(article):
    """Le résumé sans balises HTML, limité à ses LONGUEUR_RESUME premiers caractères."""
    texte = re.sub(r"<[^>]+>", " ", article.get("summary", ""))
    return texte[:LONGUEUR_RESUME]


def est_pertinent(titre, resume, mots_cles, mots_exclus):
    """Renvoie True si l'article mérite d'être ajouté au tableau."""
    texte = (titre + " " + resume).lower()          # titre + résumé, sans majuscules
    nb_mots_cles = sum(contient_mot(texte, mot) for mot in mots_cles)
    sujet_exclu = any(contient_mot(texte, mot) for mot in mots_exclus)

    if sujet_exclu:
        return nb_mots_cles >= 2                     # sujet exclu : il faut au moins 2 mots-clés
    return nb_mots_cles >= 1                         # sinon : 1 mot-clé suffit


# ---------------------------------------------------------------------------
# Lecture et écriture dans Google Sheets
# ---------------------------------------------------------------------------

def ouvrir_tableau():
    """Se connecte au Google Sheets avec la clé du robot et renvoie l'onglet « Veille »."""
    if "GOOGLE_CREDENTIALS" in os.environ:                      # sur GitHub Actions
        client = gspread.service_account_from_dict(json.loads(os.environ["GOOGLE_CREDENTIALS"]))
    elif FICHIER_CLE.exists():                                   # sur mon PC
        client = gspread.service_account(filename=FICHIER_CLE)
    else:
        raise RuntimeError("Clé Google introuvable : ajoute le secret GOOGLE_CREDENTIALS "
                           "(GitHub) ou le fichier cle_google.json (PC).")
    return client.open_by_key(ID_GOOGLE_SHEET).worksheet("Veille")


def deja_presents(lignes):
    """Titres et liens déjà dans le tableau, pour éviter les doublons."""
    deja_vus = set()
    for ligne in lignes:
        if len(ligne) > COL_ARTICLE and ligne[COL_ARTICLE]:
            deja_vus.add(ligne[COL_ARTICLE].strip().lower())
        if len(ligne) > COL_LIEN and ligne[COL_LIEN]:
            deja_vus.add(ligne[COL_LIEN].strip())
    return deja_vus


def proteger(texte):
    """Empêche un texte venu d'un flux RSS d'être lu comme une formule par Google Sheets."""
    return "'" + texte if texte[:1] in ("=", "+", "-", "@") else texte


def nouvelle_ligne(numero, source, article):
    """Une ligne du tableau, colonne par colonne de A à P."""
    date = article.get("published_parsed") or article.get("updated_parsed")
    return [
        "À trier", proteger(article.title), proteger(source),        # Statut, Article, Source
        datetime(*date[:3]).strftime("%d/%m/%Y") if date else "",     # Date
        proteger(article.link), "",                                   # Lien, Résumé
        "", "", "non", "",                                            # Niveau, Phase, Lu ?, Notes
        "", "", "",                                                   # Langue, Date des faits, Mot-clé
        numero, "Agent", "",                                          # ID, Ajouté par, Score
    ]


# ---------------------------------------------------------------------------
# La collecte complète, en 3 étapes
# ---------------------------------------------------------------------------

def collecter(mots_cles, mots_exclus, afficher=print, etape=lambda numero: None):
    """Lance les 3 étapes et renvoie le nombre d'articles ajoutés.

    `afficher` reçoit les messages à montrer, `etape` le numéro de l'étape en cours :
    l'interface s'en sert pour mettre à jour la fenêtre.
    """
    # Étape 1 : lire les flux
    etape(1)
    articles = []
    for source, url in SOURCES.items():
        flux = feedparser.parse(url)
        afficher(f"{source} : {len(flux.entries)} articles lus")
        articles += [(source, article) for article in flux.entries]

    # Étape 2 : trier
    etape(2)
    tableau = ouvrir_tableau()
    lignes = tableau.get_all_values()[PREMIERE_LIGNE - 1:]
    lignes = [l for l in lignes if len(l) > COL_ARTICLE and l[COL_ARTICLE]]   # lignes remplies
    deja_vus = deja_presents(lignes)
    gardes = []
    for source, article in articles:
        nouveau = article.link not in deja_vus and article.title.strip().lower() not in deja_vus
        if nouveau and est_recent(article) and est_pertinent(
                article.title, debut_du_resume(article), mots_cles, mots_exclus):
            gardes.append((source, article))
            deja_vus.add(article.link)
            afficher(f"  + {article.title}")

    # Étape 3 : enregistrer
    etape(3)
    nouvelles = [nouvelle_ligne(len(lignes) + i + 1, source, article)
                 for i, (source, article) in enumerate(gardes)]
    if nouvelles:
        # USER_ENTERED : la date devient une vraie date (tri possible dans l'onglet Mobile) ;
        # les textes passent par proteger(), donc aucun ne peut devenir une formule.
        tableau.append_rows(nouvelles, value_input_option="USER_ENTERED", table_range="A1")

    afficher(f"\n{len(gardes)} nouvel(s) article(s) ajouté(s) avec le statut « À trier ».")
    return len(gardes)


if __name__ == "__main__":
    collecter(*charger_mots_cles())
