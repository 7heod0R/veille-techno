"""
Moteur de collecte pour ma veille technologique.

Les 3 étapes (les mêmes que sur le schéma de l'interface) :
  1. lire les flux RSS de mes sources ;
  2. trier : ignorer les doublons et les articles sans mes mots-clés ;
  3. enregistrer les articles gardés dans l'Excel (statut « À trier »).

Utilisable de deux façons :
  - python veille.py     -> automatique (GitHub Actions, chaque lundi)
  - python interface.py  -> fenêtre graphique sur mon PC
"""

import re
from datetime import datetime
from pathlib import Path

import feedparser
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

DOSSIER = Path(__file__).parent
FICHIER_EXCEL = DOSSIER / "veille_ci_cd.xlsx"
FICHIER_MOTS_CLES = DOSSIER / "mots_cles.txt"

# Les mêmes sources que dans mon Feedly
SOURCES = {
    "InfoQ": "https://feed.infoq.com/Devops/news/",
    "GitHub Changelog": "https://github.blog/changelog/feed/",
    "CNCF": "https://www.cncf.io/feed/",
    "Kubernetes Blog": "https://kubernetes.io/feed.xml",
    # Copier l'adresse du flux depuis Feedly (clic sur la source > paramètres) :
    # "DevSecOps Documentation": "https://...",
}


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


def est_pertinent(titre, resume, mots_cles, mots_exclus):
    """Renvoie True si l'article mérite d'être ajouté dans l'Excel."""
    texte = (titre + " " + resume).lower()          # titre + résumé, sans majuscules
    nb_mots_cles = sum(contient_mot(texte, mot) for mot in mots_cles)
    sujet_exclu = any(contient_mot(texte, mot) for mot in mots_exclus)

    if sujet_exclu:
        return nb_mots_cles >= 2                     # sujet exclu : il faut au moins 2 mots-clés
    return nb_mots_cles >= 1                         # sinon : 1 mot-clé suffit


# ---------------------------------------------------------------------------
# Lecture et écriture de l'Excel
# ---------------------------------------------------------------------------

def deja_presents(feuille):
    """Liens et titres déjà dans l'Excel, pour éviter les doublons."""
    deja_vus = set()
    for ligne in range(5, feuille.max_row + 1):
        titre = feuille.cell(ligne, 5).value
        lien = feuille.cell(ligne, 12).hyperlink
        if titre:
            deja_vus.add(titre.strip().lower())
        if lien:
            deja_vus.add(lien.target)
    return deja_vus


def derniere_ligne(feuille):
    """Numéro de la dernière ligne qui contient un article."""
    ligne = 4
    while feuille.cell(ligne + 1, 5).value:
        ligne += 1
    return ligne


def ajouter_article(feuille, ligne, source, article):
    """Écrit un article sur une nouvelle ligne de l'Excel."""
    date = article.get("published_parsed") or article.get("updated_parsed")
    valeurs = {
        1: ligne - 4,                                # ID
        4: "À trier",                                # Statut
        5: article.title,                            # Article
        6: source,                                   # Source
        8: datetime(*date[:3]) if date else None,    # Date
        12: article.link,                            # Lien
        13: "Agent",                                 # Ajouté par
        15: "non",                                   # Lu ?
    }
    for colonne, valeur in valeurs.items():
        cellule = feuille.cell(ligne, colonne, valeur)
        cellule.font = Font(name="Arial", size=10)
        cellule.alignment = Alignment(vertical="top", wrap_text=True)
    feuille.cell(ligne, 8).number_format = "DD/MM/YYYY"
    feuille.cell(ligne, 12).hyperlink = article.link
    feuille.cell(ligne, 12).font = Font(name="Arial", size=9, color="0563C1", underline="single")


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
    classeur = load_workbook(FICHIER_EXCEL)
    feuille = classeur["Veille"]
    deja_vus = deja_presents(feuille)
    gardes = []
    for source, article in articles:
        nouveau = article.link not in deja_vus and article.title.strip().lower() not in deja_vus
        if nouveau and est_pertinent(article.title, article.get("summary", ""), mots_cles, mots_exclus):
            gardes.append((source, article))
            deja_vus.add(article.link)
            afficher(f"  + {article.title}")

    # Étape 3 : enregistrer
    etape(3)
    ligne = derniere_ligne(feuille)
    for source, article in gardes:
        ligne += 1
        ajouter_article(feuille, ligne, source, article)
    feuille.auto_filter.ref = f"A4:P{ligne}"
    classeur.save(FICHIER_EXCEL)

    afficher(f"\n{len(gardes)} nouvel(s) article(s) ajouté(s) avec le statut « À trier ».")
    return len(gardes)


if __name__ == "__main__":
    collecter(*charger_mots_cles())
