"""
Fenêtre graphique pour lancer la collecte de veille à la main.

Lancement :  python interface.py
"""

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

import veille

# --- Couleurs et police (le même bleu que l'en-tête de l'Excel)
BLEU, BLEU_FONCE, BLEU_CLAIR = "#1F4E78", "#163A5A", "#E8EEF5"
FOND, CARTE, BORDURE = "#F3F5F8", "#FFFFFF", "#DDE3EA"
TEXTE, GRIS, VERT = "#1F2937", "#6B7280", "#1E7B3C"
POLICE = "Segoe UI"

ETAPES = ["Lire les flux RSS", "Trier les articles", "Enregistrer dans l'Excel"]
ETATS = {                     # couleur de fond, couleur du texte, symbole
    "attente":  ("#EEF1F5", GRIS, "○"),
    "en_cours": ("#FFF4D6", "#8A5A00", "●"),
    "fait":     ("#DDF3E4", VERT, "✓"),
}


def ouvrir(chemin):
    """Ouvre un fichier ou un dossier avec le programme par défaut du système."""
    if sys.platform == "win32":
        os.startfile(chemin)
    elif sys.platform == "darwin":
        subprocess.run(["open", chemin])
    else:
        subprocess.run(["xdg-open", chemin])


def carte(parent, titre, aide=""):
    """Un bloc blanc avec un titre, comme une carte."""
    cadre = tk.Frame(parent, bg=CARTE, highlightthickness=1, highlightbackground=BORDURE, padx=16, pady=12)
    entete = tk.Frame(cadre, bg=CARTE)
    entete.pack(fill="x", pady=(0, 8))
    tk.Label(entete, text=titre, bg=CARTE, fg=TEXTE, font=(POLICE, 11, "bold")).pack(side="left")
    tk.Label(entete, text=aide, bg=CARTE, fg=GRIS, font=(POLICE, 9)).pack(side="left", padx=8)
    return cadre


def bouton(parent, texte, commande, principal=True):
    """Un bouton plat : bleu plein (principal) ou blanc bordé de bleu (secondaire)."""
    fond, couleur, survol = (BLEU, "white", BLEU_FONCE) if principal else (CARTE, BLEU, BLEU_CLAIR)
    b = tk.Button(parent, text=texte, command=commande, bg=fond, fg=couleur, font=(POLICE, 10, "bold"),
                  activebackground=survol, activeforeground=couleur, disabledforeground="#A9B8C8",
                  relief="flat", bd=0, padx=18, pady=8, cursor="hand2",
                  highlightthickness=0 if principal else 1, highlightbackground=BLEU)
    b.bind("<Enter>", lambda e: b["state"] == "normal" and b.configure(bg=survol))
    b.bind("<Leave>", lambda e: b.configure(bg=fond))
    return b


def zone_texte(parent, mots, hauteur):
    """Une zone de saisie pré-remplie, un mot par ligne."""
    zone = tk.Text(parent, height=hauteur, width=36, font=(POLICE, 10), bg="#FAFBFC", fg=TEXTE,
                   relief="flat", padx=10, pady=8, insertbackground=BLEU,
                   highlightthickness=1, highlightbackground=BORDURE, highlightcolor=BLEU)
    zone.insert("1.0", "\n".join(mots))
    zone.pack(fill="both", expand=True)
    return zone


class Fenetre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Veille technologique")
        self.configure(bg=FOND)
        self.resizable(False, False)

        # --- Bandeau du haut
        bandeau = tk.Frame(self, bg=BLEU, padx=24, pady=16)
        bandeau.pack(fill="x")
        tk.Label(bandeau, text="Veille technologique", bg=BLEU, fg="white",
                 font=(POLICE, 18, "bold")).pack(anchor="w")
        tk.Label(bandeau, text="Collecte des articles de mes flux RSS  ·  BTS SIO SLAM", bg=BLEU,
                 fg="#C9D8E8", font=(POLICE, 10)).pack(anchor="w")

        corps = tk.Frame(self, bg=FOND, padx=24, pady=16)
        corps.pack(fill="both")

        # --- Le schéma : les 3 étapes, qui changent de couleur pendant la collecte
        bloc = carte(corps, "Étapes de la collecte")
        bloc.pack(fill="x")
        ligne = tk.Frame(bloc, bg=CARTE)
        ligne.pack()
        self.cases = []
        for i, nom in enumerate(ETAPES):
            if i > 0:
                tk.Label(ligne, text="›", bg=CARTE, fg=GRIS, font=(POLICE, 18)).pack(side="left", padx=10)
            case = tk.Label(ligne, width=24, pady=9, font=(POLICE, 10, "bold"))
            case.pack(side="left")
            self.cases.append((case, nom))
        self.etape(0)

        # --- Les mots-clés, chargés depuis mots_cles.txt
        mots_cles, mots_exclus = veille.charger_mots_cles()
        colonnes = tk.Frame(corps, bg=FOND)
        colonnes.pack(fill="x", pady=14)
        gauche = carte(colonnes, "Mots-clés", "un par ligne")
        gauche.pack(side="left", fill="both", expand=True, padx=(0, 7))
        droite = carte(colonnes, "Sujets exclus", "gardés seulement avec 2 mots-clés")
        droite.pack(side="left", fill="both", expand=True, padx=(7, 0))
        self.zone_mots = zone_texte(gauche, mots_cles, hauteur=7)
        self.zone_exclus = zone_texte(droite, mots_exclus, hauteur=7)

        # --- Le bouton principal
        self.bouton = bouton(corps, "▶   Lancer la collecte", self.lancer)
        self.bouton.configure(font=(POLICE, 11, "bold"), pady=10)
        self.bouton.pack(fill="x")

        # --- Le journal, façon console
        bloc = carte(corps, "Journal")
        bloc.pack(fill="x", pady=14)
        self.journal = tk.Text(bloc, height=9, font=("Consolas", 10), bg="#1E293B", fg="#E2E8F0",
                               relief="flat", padx=12, pady=10, state="disabled")
        self.journal.pack(fill="x")
        self.journal.tag_configure("info", foreground="#93C5FD")
        self.journal.tag_configure("ajout", foreground="#86EFAC")
        self.journal.tag_configure("fin", foreground="white", font=("Consolas", 10, "bold"))

        # --- Le résultat et les liens vers l'Excel
        bas = tk.Frame(corps, bg=FOND)
        bas.pack(fill="x")
        self.resultat = tk.Label(bas, text="Prêt.", bg=FOND, fg=GRIS, font=(POLICE, 10, "bold"))
        self.resultat.pack(side="left")
        bouton(bas, "Ouvrir le dossier", lambda: ouvrir(veille.DOSSIER), principal=False).pack(side="right")
        self.bouton_excel = bouton(bas, "Ouvrir l'Excel", lambda: ouvrir(veille.FICHIER_EXCEL))
        self.bouton_excel.configure(state="disabled")
        self.bouton_excel.pack(side="right", padx=8)

    @staticmethod
    def lire(zone):
        """Renvoie les lignes non vides d'une zone de saisie, en minuscules."""
        return [ligne.strip().lower() for ligne in zone.get("1.0", "end").splitlines() if ligne.strip()]

    def etape(self, numero):
        """Colore le schéma : étapes finies en vert, étape en cours en jaune, les autres en gris."""
        for i, (case, nom) in enumerate(self.cases, start=1):
            etat = "fait" if i < numero else "en_cours" if i == numero else "attente"
            fond, couleur, symbole = ETATS[etat]
            case.configure(text=f"{symbole}  {nom}", bg=fond, fg=couleur)
        self.update()

    def afficher(self, message):
        """Ajoute une ligne colorée dans le journal."""
        style = "ajout" if message.startswith("  +") else "info" if "articles lus" in message else "fin"
        self.journal.configure(state="normal")
        self.journal.insert("end", message + "\n", style)
        self.journal.see("end")
        self.journal.configure(state="disabled")
        self.update()

    def lancer(self):
        mots_cles, mots_exclus = self.lire(self.zone_mots), self.lire(self.zone_exclus)
        if not mots_cles:
            messagebox.showwarning("Mots-clés manquants", "Ajoute au moins un mot-clé.")
            return

        veille.enregistrer_mots_cles(mots_cles, mots_exclus)
        self.bouton.configure(state="disabled", text="Collecte en cours…")
        self.bouton_excel.configure(state="disabled")
        self.journal.configure(state="normal")
        self.journal.delete("1.0", "end")
        self.resultat.configure(text="Collecte en cours…", fg=GRIS)

        try:
            nombre = veille.collecter(mots_cles, mots_exclus, self.afficher, self.etape)
            self.etape(len(ETAPES) + 1)                      # tout en vert
            self.resultat.configure(text=f"✓  Terminé : {nombre} article(s) ajouté(s)", fg=VERT)
            self.bouton_excel.configure(state="normal")
        except PermissionError:
            messagebox.showerror("Excel ouvert", "Ferme le fichier Excel, puis relance la collecte.")
            self.resultat.configure(text="Prêt.", fg=GRIS)
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))
            self.resultat.configure(text="Prêt.", fg=GRIS)
        finally:
            self.bouton.configure(state="normal", text="▶   Lancer la collecte")


if __name__ == "__main__":
    Fenetre().mainloop()
