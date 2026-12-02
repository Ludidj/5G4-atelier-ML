"""Interface graphique du gestionnaire de bibliothèque."""

from pathlib import Path

import customtkinter as ctk

try:
    import bibliotheque_binding as bb
except ImportError:  # le module C++ n'est pas encore compilé
    bb = None

# Style commun aux boutons d'action : fond vert, écriture blanche.
VERT = "#2E8B57"
VERT_SURVOL = "#246B43"
BLANC = "#FFFFFF"

# Style de la liste des livres : rectangles de couleurs différentes.
COULEURS_LIVRES = (
    "#5B8FF9",
    "#5AD8A6",
    "#F6BD16",
    "#E8684A",
    "#6DC8EC",
    "#9270CA",
    "#FF9D4D",
    "#269A99",
)
POLICE_LIVRES = ("Times New Roman", 16)

# Données du TP C++ (books.txt / users.txt).
DONNEES = Path(__file__).resolve().parent.parent / "agent" / "data"


class Fenetre(ctk.CTk):
    """Fenêtre principale de l'application."""

    def __init__(self):
        super().__init__()
        self.title("Gestionnaire de bibliothèque")
        self.geometry("1000x700")

        self.cadre_recherche = None
        self.options_recherche = {}
        self.fenetres_ouvertes = {}
        self.bibliotheque = None
        self.erreur_bibliotheque = None

        # Panneau latéral gauche regroupant les actions sur les livres.
        self.panneau_gauche = ctk.CTkFrame(self, width=200)
        self.panneau_gauche.pack(side="left", fill="y", padx=10, pady=10)
        self.panneau_gauche.pack_propagate(False)

        self.bouton_ajouter = ctk.CTkButton(
            self.panneau_gauche,
            text="Ajouter un livre",
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=self.ajouter_livre,
        )
        self.bouton_ajouter.pack(fill="x", padx=10, pady=(10, 5))

        self.bouton_supprimer = ctk.CTkButton(
            self.panneau_gauche,
            text="Supprimer un livre",
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=self.supprimer_livre,
        )
        self.bouton_supprimer.pack(fill="x", padx=10, pady=(5, 5))

        self.bouton_rechercher = ctk.CTkButton(
            self.panneau_gauche,
            text="Rechercher",
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=self.afficher_options_recherche,
        )
        self.bouton_rechercher.pack(fill="x", padx=10, pady=(5, 10))

        self.bouton_afficher_tous = ctk.CTkButton(
            self.panneau_gauche,
            text="Afficher tous les livres",
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=self.afficher_tous_les_livres,
        )
        self.bouton_afficher_tous.pack(fill="x", padx=10, pady=(5, 10))

        # Zone de droite, vide au départ, où s'affiche la liste des livres.
        self.zone_livres = ctk.CTkScrollableFrame(self)
        self.zone_livres.pack(
            side="left", fill="both", expand=True, padx=(0, 10), pady=10
        )

    def afficher_tous_les_livres(self):
        """Affiche dans la zone de droite tous les livres de la bibliothèque C++."""
        for widget in self.zone_livres.winfo_children():
            widget.destroy()

        bibliotheque = self.charger_bibliotheque()
        if bibliotheque is None:
            self.afficher_message(self.zone_livres, self.erreur_bibliotheque)
            return

        livres = bibliotheque.get_all_books()
        if not livres:
            self.afficher_message(self.zone_livres, "Aucun livre dans la bibliothèque.")
            return

        for index, livre in enumerate(livres):
            couleur = COULEURS_LIVRES[index % len(COULEURS_LIVRES)]
            carte = ctk.CTkFrame(self.zone_livres, fg_color=couleur, corner_radius=10)
            carte.pack(fill="x", padx=6, pady=5)

            ctk.CTkLabel(
                carte,
                text=livre.get_title(),
                text_color=BLANC,
                font=ctk.CTkFont(family=POLICE_LIVRES[0], size=16, weight="bold"),
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=12, pady=(8, 0))

            ctk.CTkLabel(
                carte,
                text=livre.get_author(),
                text_color=BLANC,
                font=ctk.CTkFont(family=POLICE_LIVRES[0], size=16),
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=12, pady=(0, 8))

    def creer_fenetre_action(self, cle, titre, hauteur):
        """Ouvre (ou réutilise) une fenêtre d'action rattachée à la fenêtre principale."""
        fenetre = self.fenetres_ouvertes.get(cle)
        if fenetre is not None and fenetre.winfo_exists():
            fenetre.focus()
            return fenetre

        fenetre = ctk.CTkToplevel(self)
        fenetre.title(titre)
        fenetre.geometry(f"440x{hauteur}")
        fenetre.transient(self)

        ctk.CTkLabel(
            fenetre, text=titre, font=ctk.CTkFont(size=16)
        ).pack(pady=(15, 5))

        self.fenetres_ouvertes[cle] = fenetre
        return fenetre

    def ajouter_livre(self):
        """Ajoute un livre à la bibliothèque C++ depuis une fenêtre de saisie."""
        bibliotheque = self.charger_bibliotheque()
        if bibliotheque is None:
            self.afficher_message(self.zone_livres, self.erreur_bibliotheque)
            return

        fenetre = self.creer_fenetre_action("ajouter", "Ajouter un livre", 400)

        champs = {}
        for cle, libelle in (("titre", "Titre"), ("auteur", "Auteur"), ("isbn", "ISBN")):
            ctk.CTkLabel(fenetre, text=libelle, anchor="w").pack(
                fill="x", padx=15, pady=(10, 2)
            )
            champ = ctk.CTkEntry(fenetre, placeholder_text=libelle)
            champ.pack(fill="x", padx=15)
            champs[cle] = champ

        message = ctk.CTkLabel(fenetre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            titre = champs["titre"].get().strip()
            auteur = champs["auteur"].get().strip()
            isbn = champs["isbn"].get().strip()
            if not (titre and auteur and isbn):
                message.configure(text="Titre, auteur et ISBN sont obligatoires.")
                return

            bibliotheque.add_book(bb.Book(titre, auteur, isbn))
            message.configure(text=f"« {titre} » a été ajouté.")
            for champ in champs.values():
                champ.delete(0, "end")
            self.afficher_tous_les_livres()

        ctk.CTkButton(
            fenetre,
            text="Ajouter",
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(fill="x", padx=15, pady=(0, 15))

    def supprimer_livre(self):
        """Supprime un livre de la bibliothèque C++ à partir de son ISBN."""
        bibliotheque = self.charger_bibliotheque()
        if bibliotheque is None:
            self.afficher_message(self.zone_livres, self.erreur_bibliotheque)
            return

        fenetre = self.creer_fenetre_action("supprimer", "Supprimer un livre", 260)

        ctk.CTkLabel(fenetre, text="ISBN du livre à supprimer", anchor="w").pack(
            fill="x", padx=15, pady=(15, 2)
        )
        champ = ctk.CTkEntry(fenetre, placeholder_text="ISBN")
        champ.pack(fill="x", padx=15)

        message = ctk.CTkLabel(fenetre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            isbn = champ.get().strip()
            if not isbn:
                message.configure(text="Veuillez saisir un ISBN.")
                return

            if bibliotheque.remove_book(isbn):
                message.configure(text=f"Le livre ISBN {isbn} a été supprimé.")
                champ.delete(0, "end")
                self.afficher_tous_les_livres()
            else:
                message.configure(text=f"Aucun livre avec l'ISBN {isbn}.")

        ctk.CTkButton(
            fenetre,
            text="Supprimer",
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(fill="x", padx=15, pady=(0, 15))

        champ.bind("<Return>", lambda _event: valider())
        champ.focus_set()

    def afficher_options_recherche(self):
        """Affiche ou masque les deux options de recherche sous le bouton."""
        if self.cadre_recherche is not None and self.cadre_recherche.winfo_exists():
            self.cadre_recherche.destroy()
            self.cadre_recherche = None
            self.options_recherche.clear()
            return

        self.cadre_recherche = ctk.CTkFrame(self.panneau_gauche)
        self.cadre_recherche.pack(
            fill="x", padx=10, pady=(0, 10), after=self.bouton_rechercher
        )

        for critere, libelle in (("titre", "Par titre"), ("auteur", "Par auteur")):
            option = ctk.CTkLabel(
                self.cadre_recherche, text=libelle, anchor="w", cursor="hand2"
            )
            option.pack(fill="x", padx=5, pady=(5, 0))
            option.bind(
                "<Button-1>",
                lambda _event, choix=critere: self.ouverture_fenetre(choix),
            )
            self.options_recherche[critere] = option

    def ouverture_fenetre(self, critere):
        """Ouvre, selon l'option choisie, une nouvelle fenêtre rattachée à celle-ci."""
        fenetre = self.fenetres_ouvertes.get(critere)
        if fenetre is not None and fenetre.winfo_exists():
            fenetre.focus()
            return

        fenetre = ctk.CTkToplevel(self)
        fenetre.title(f"Recherche par {critere}")
        fenetre.geometry("520x450")
        fenetre.transient(self)

        ctk.CTkLabel(
            fenetre,
            text=f"Rechercher un livre par {critere}",
            font=ctk.CTkFont(size=16),
        ).pack(pady=(15, 8))

        cadre_saisie = ctk.CTkFrame(fenetre, fg_color="transparent")
        cadre_saisie.pack(fill="x", padx=15)

        champ = ctk.CTkEntry(cadre_saisie, placeholder_text=f"Texte du {critere}")
        champ.pack(side="left", fill="x", expand=True, padx=(0, 8))

        resultats = ctk.CTkScrollableFrame(fenetre, label_text="Résultats")
        resultats.pack(fill="both", expand=True, padx=15, pady=10)

        bouton = ctk.CTkButton(
            cadre_saisie,
            text="Rechercher",
            width=110,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=lambda: self.rechercher_livres(critere, champ, resultats),
        )
        bouton.pack(side="left")
        champ.bind(
            "<Return>",
            lambda _event: self.rechercher_livres(critere, champ, resultats),
        )

        self.fenetres_ouvertes[critere] = fenetre
        champ.focus_set()

    def rechercher_livres(self, critere, champ, resultats):
        """Interroge la bibliothèque C++ et affiche les livres trouvés."""
        for widget in resultats.winfo_children():
            widget.destroy()

        texte = champ.get().strip()
        if not texte:
            self.afficher_message(resultats, "Veuillez saisir un texte à rechercher.")
            return

        bibliotheque = self.charger_bibliotheque()
        if bibliotheque is None:
            self.afficher_message(resultats, self.erreur_bibliotheque)
            return

        if critere == "titre":
            livres = bibliotheque.search_books_by_title(texte)
        else:
            livres = bibliotheque.search_books_by_author(texte)

        if not livres:
            self.afficher_message(resultats, "Aucun livre ne correspond à cette recherche.")
            return

        for livre in livres:
            if livre.is_available():
                etat = "disponible"
            else:
                etat = f"emprunté par {livre.get_borrower_id()}"
            ctk.CTkLabel(
                resultats,
                text=(
                    f"{livre.get_title()} — {livre.get_author()}\n"
                    f"ISBN {livre.get_isbn()} · {etat}"
                ),
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=5, pady=4)

    def charger_bibliotheque(self):
        """Charge les données du TP C++ dans un objet Library (une seule fois)."""
        if self.bibliotheque is not None:
            return self.bibliotheque
        if self.erreur_bibliotheque is not None:
            return None
        if bb is None:
            self.erreur_bibliotheque = (
                "Module bibliotheque_binding introuvable : compilez le binding pybind11."
            )
            return None

        try:
            bibliotheque = bb.Library()
            fichiers = bb.FileManager(
                str(DONNEES / "books.txt"), str(DONNEES / "users.txt")
            )
            if not fichiers.load_library_data(bibliotheque):
                raise RuntimeError("chargement des fichiers de données impossible")
        except Exception as erreur:
            self.erreur_bibliotheque = f"Bibliothèque indisponible : {erreur}"
            return None

        self.bibliotheque = bibliotheque
        return bibliotheque

    @staticmethod
    def afficher_message(resultats, texte):
        """Affiche un message d'information dans la zone de résultats."""
        ctk.CTkLabel(resultats, text=texte, justify="left", anchor="w").pack(
            fill="x", padx=5, pady=4
        )


if __name__ == "__main__":
    app = Fenetre()
    app.mainloop()
