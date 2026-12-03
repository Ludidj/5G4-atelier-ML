"""Interface graphique du gestionnaire de bibliothèque."""

from datetime import datetime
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

# Style de la liste des livres : rectangles de couleurs différentes,
# tons clairs pour que le texte vert reste lisible.
COULEURS_LIVRES = (
    "#E6F0FF",
    "#DCF7EA",
    "#FFF6CC",
    "#FFE3DB",
    "#D9F2F8",
    "#EDE4FF",
    "#FFE8D1",
    "#D5F0EF",
)
POLICE_LIVRES = ("Times New Roman", 16)
POLICE_JOURNAL = ("Times New Roman", 13)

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
        self.bibliotheque = None
        self.fichiers = None
        self.erreur_bibliotheque = None

        # Panneau latéral gauche regroupant les actions sur les livres.
        self.panneau_gauche = ctk.CTkFrame(self, width=240)
        self.panneau_gauche.pack(side="left", fill="y", padx=10, pady=10)
        self.panneau_gauche.pack_propagate(False)

        self.bouton_ajouter = self.creer_bouton("Ajouter un livre", self.ajouter_livre)
        self.bouton_supprimer = self.creer_bouton(
            "Supprimer un livre", self.supprimer_livre
        )
        self.bouton_rechercher = self.creer_bouton(
            "Rechercher", self.afficher_options_recherche
        )
        self.bouton_afficher_tous = self.creer_bouton(
            "Afficher tous les livres", self.afficher_tous_les_livres
        )
        self.bouton_afficher_disponibles = self.creer_bouton(
            "Afficher les livres disponibles", self.afficher_livres_disponibles
        )
        self.bouton_emprunter = self.creer_bouton(
            "Emprunter un livre", self.emprunter_livre
        )
        self.bouton_retourner = self.creer_bouton(
            "Retourner un livre", self.retourner_livre
        )
        self.bouton_ajouter_utilisateur = self.creer_bouton(
            "Ajouter un utilisateur", self.ajouter_utilisateur
        )
        self.bouton_utilisateurs = self.creer_bouton(
            "Afficher tous les utilisateurs", self.afficher_tous_les_utilisateurs
        )
        self.bouton_statistiques = self.creer_bouton(
            "Statistiques de la bibliothèque", self.afficher_statistiques
        )
        self.bouton_sauvegarder = self.creer_bouton(
            "Sauvegarder les données", self.sauvegarder_donnees
        )
        self.bouton_sauvegarde = self.creer_bouton(
            "Créer une sauvegarde", self.creer_sauvegarde
        )
        self.bouton_quitter = self.creer_bouton(
            "Quitter", self.quitter, cote="bottom"
        )

        # Journal des actions (ajout, suppression, emprunt, retour).
        self.cadre_journal = ctk.CTkFrame(self, height=170)
        self.cadre_journal.pack(side="bottom", fill="x", padx=(0, 10), pady=(0, 10))
        self.cadre_journal.pack_propagate(False)

        ctk.CTkLabel(
            self.cadre_journal, text="Journal des actions", anchor="w"
        ).pack(fill="x", padx=10, pady=(6, 0))

        self.journal = ctk.CTkTextbox(
            self.cadre_journal,
            height=120,
            font=ctk.CTkFont(family=POLICE_JOURNAL[0], size=POLICE_JOURNAL[1]),
        )
        self.journal.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self.journal.configure(state="disabled")

        # Zone de droite, vide au départ, où s'affiche la liste des livres.
        self.zone_livres = ctk.CTkScrollableFrame(self)
        self.zone_livres.pack(
            side="left", fill="both", expand=True, padx=(0, 10), pady=10
        )

    def creer_bouton(self, texte, commande, cote="top"):
        """Crée un bouton vert du panneau latéral et le place dans la pile."""
        bouton = ctk.CTkButton(
            self.panneau_gauche,
            text=texte,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            font=ctk.CTkFont(size=12),
            command=commande,
        )
        bouton.pack(side=cote, fill="x", padx=10, pady=4)
        return bouton

    def preparer_affichage(self):
        """Vide la zone de droite puis retourne la bibliothèque (None si erreur)."""
        for widget in self.zone_livres.winfo_children():
            widget.destroy()

        bibliotheque = self.charger_bibliotheque()
        if bibliotheque is None:
            self.afficher_message(self.zone_livres, self.erreur_bibliotheque)
        return bibliotheque

    def afficher_cartes(self, elements, lignes, parent=None):
        """Affiche une carte colorée par élément, la première ligne en gras."""
        parent = self.zone_livres if parent is None else parent
        for index, element in enumerate(elements):
            couleur = COULEURS_LIVRES[index % len(COULEURS_LIVRES)]
            carte = ctk.CTkFrame(parent, fg_color=couleur, corner_radius=10)
            carte.pack(fill="x", padx=6, pady=5)

            textes = lignes(element)
            for position, texte in enumerate(textes):
                haut = 8 if position == 0 else 0
                bas = 8 if position == len(textes) - 1 else 0
                ctk.CTkLabel(
                    carte,
                    text=texte,
                    text_color=VERT,
                    font=ctk.CTkFont(
                        family=POLICE_LIVRES[0],
                        size=POLICE_LIVRES[1],
                        weight="bold" if position == 0 else "normal",
                    ),
                    justify="left",
                    anchor="w",
                ).pack(fill="x", padx=12, pady=(haut, bas))

    def emprunteur_livre(self, livre):
        """Retourne le nom de l'emprunteur (ou son identifiant à défaut)."""
        if livre.is_available():
            return ""
        identifiant = livre.get_borrower_id()
        utilisateur = self.bibliotheque.find_user_by_id(identifiant)
        if utilisateur is not None:
            return utilisateur.get_name()
        return identifiant

    def ligne_journal(self, action, livre):
        """Construit une ligne de journal au format des fichiers books.txt."""
        disponible = "1" if livre.is_available() else "0"
        return (
            f"{datetime.now():%Y-%m-%d %H:%M:%S} - [{action}] "
            f"{livre.get_title()}|{livre.get_author()}|{livre.get_isbn()}|"
            f"{disponible}|{self.emprunteur_livre(livre)}"
        )

    def ecrire_journal(self, ligne):
        """Ajoute une ligne au journal affiché en bas de la fenêtre."""
        self.journal.configure(state="normal")
        self.journal.insert("end", ligne + "\n")
        self.journal.see("end")
        self.journal.configure(state="disabled")

    def afficher_tous_les_livres(self):
        """Affiche dans la zone de droite tous les livres de la bibliothèque C++."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return

        livres = bibliotheque.get_all_books()
        if not livres:
            self.afficher_message(self.zone_livres, "Aucun livre dans la bibliothèque.")
            return

        self.afficher_cartes(
            livres, lambda livre: (livre.get_title(), livre.get_author(), livre.get_isbn())
        )

    def afficher_livres_disponibles(self):
        """Affiche les livres qui ne sont pas empruntés."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return

        livres = bibliotheque.get_available_books()
        if not livres:
            self.afficher_message(
                self.zone_livres, "Aucun livre disponible pour emprunt."
            )
            return

        self.afficher_cartes(
            livres, lambda livre: (livre.get_title(), livre.get_author())
        )

    def afficher_tous_les_utilisateurs(self):
        """Affiche dans la zone de droite tous les utilisateurs enregistrés."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return

        utilisateurs = bibliotheque.get_all_users()
        if not utilisateurs:
            self.afficher_message(self.zone_livres, "Aucun utilisateur enregistré.")
            return

        self.afficher_cartes(
            utilisateurs,
            lambda utilisateur: (
                utilisateur.get_name(),
                f"Identifiant : {utilisateur.get_user_id()}",
                f"Livres empruntés : {utilisateur.number_of_borrowed_books()}",
            ),
        )

    def creer_formulaire(self, titre, champs_definis):
        """Affiche un formulaire de saisie dans la zone de droite de la fenêtre."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return None, None, None

        cadre = ctk.CTkFrame(self.zone_livres)
        cadre.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(
            cadre, text=titre, font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=15, pady=(12, 5))

        champs = {}
        for cle, libelle in champs_definis:
            ctk.CTkLabel(cadre, text=libelle, anchor="w").pack(
                fill="x", padx=15, pady=(10, 2)
            )
            champ = ctk.CTkEntry(cadre, placeholder_text=libelle)
            champ.pack(fill="x", padx=15)
            champs[cle] = champ

        return bibliotheque, cadre, champs

    def ajouter_livre(self):
        """Affiche le formulaire d'ajout dans la zone de droite de la fenêtre."""
        bibliotheque, cadre, champs = self.creer_formulaire(
            "Ajouter un livre",
            (("titre", "Titre"), ("auteur", "Auteur"), ("isbn", "ISBN")),
        )
        if cadre is None:
            return

        message = ctk.CTkLabel(cadre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            titre = champs["titre"].get().strip()
            auteur = champs["auteur"].get().strip()
            isbn = champs["isbn"].get().strip()
            if not (titre and auteur and isbn):
                message.configure(text="Titre, auteur et ISBN sont obligatoires.")
                return

            nouveau_livre = bb.Book(titre, auteur, isbn)
            bibliotheque.add_book(nouveau_livre)
            self.ecrire_journal(self.ligne_journal("AJOUT LIVRE", nouveau_livre))
            self.afficher_tous_les_livres()

        ctk.CTkButton(
            cadre,
            text="Ajouter",
            width=160,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(anchor="w", padx=15, pady=(0, 15))

        champs["isbn"].bind("<Return>", lambda _event: valider())
        champs["titre"].focus_set()

    def supprimer_livre(self):
        """Affiche le formulaire de suppression dans la zone de droite."""
        bibliotheque, cadre, champs = self.creer_formulaire(
            "Supprimer un livre", (("isbn", "ISBN du livre à supprimer"),)
        )
        if cadre is None:
            return

        champ = champs["isbn"]
        message = ctk.CTkLabel(cadre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            isbn = champ.get().strip()
            if not isbn:
                message.configure(text="Veuillez saisir un ISBN.")
                return

            livre = bibliotheque.find_book_by_isbn(isbn)
            if livre is None:
                message.configure(text=f"Aucun livre avec l'ISBN {isbn}.")
                return

            # La ligne est construite avant la suppression : l'objet C++ est détruit ensuite.
            ligne = self.ligne_journal("SUPPRESSION LIVRE", livre)
            if bibliotheque.remove_book(isbn):
                self.ecrire_journal(ligne)
                self.afficher_tous_les_livres()

        ctk.CTkButton(
            cadre,
            text="Supprimer",
            width=160,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(anchor="w", padx=15, pady=(0, 15))

        champ.bind("<Return>", lambda _event: valider())
        champ.focus_set()

    def emprunter_livre(self):
        """Affiche le formulaire d'emprunt dans la zone de droite de la fenêtre."""
        bibliotheque, cadre, champs = self.creer_formulaire(
            "Emprunter un livre",
            (
                ("isbn", "ISBN du livre"),
                ("utilisateur", "Identifiant de l'utilisateur"),
            ),
        )
        if cadre is None:
            return

        message = ctk.CTkLabel(cadre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            isbn = champs["isbn"].get().strip()
            identifiant = champs["utilisateur"].get().strip()
            if not (isbn and identifiant):
                message.configure(text="ISBN et identifiant sont obligatoires.")
                return

            livre = bibliotheque.find_book_by_isbn(isbn)
            if livre is None:
                message.configure(text=f"Aucun livre avec l'ISBN {isbn}.")
            elif not livre.is_available():
                message.configure(text=f"« {livre.get_title()} » est déjà emprunté.")
            elif bibliotheque.find_user_by_id(identifiant) is None:
                message.configure(
                    text=f"Aucun utilisateur avec l'identifiant {identifiant}."
                )
            else:
                bibliotheque.check_out_book(isbn, identifiant)
                self.ecrire_journal(self.ligne_journal("EMPRUNT", livre))
                message.configure(
                    text=f"« {livre.get_title()} » emprunté par {identifiant}."
                )
                for champ in champs.values():
                    champ.delete(0, "end")

        ctk.CTkButton(
            cadre,
            text="Emprunter",
            width=160,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(anchor="w", padx=15, pady=(0, 15))

        champs["isbn"].bind("<Return>", lambda _event: valider())
        champs["isbn"].focus_set()

    def retourner_livre(self):
        """Affiche le formulaire de retour dans la zone de droite de la fenêtre."""
        bibliotheque, cadre, champs = self.creer_formulaire(
            "Retourner un livre", (("isbn", "ISBN du livre à retourner"),)
        )
        if cadre is None:
            return

        champ = champs["isbn"]
        message = ctk.CTkLabel(cadre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            isbn = champ.get().strip()
            if not isbn:
                message.configure(text="Veuillez saisir un ISBN.")
                return

            livre = bibliotheque.find_book_by_isbn(isbn)
            if livre is None:
                message.configure(text=f"Aucun livre avec l'ISBN {isbn}.")
            elif livre.is_available():
                message.configure(
                    text=f"« {livre.get_title()} » est déjà disponible."
                )
            elif bibliotheque.return_book(isbn):
                self.ecrire_journal(self.ligne_journal("RETOUR", livre))
                message.configure(text=f"« {livre.get_title()} » a été retourné.")
                champ.delete(0, "end")

        ctk.CTkButton(
            cadre,
            text="Retourner",
            width=160,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(anchor="w", padx=15, pady=(0, 15))

        champ.bind("<Return>", lambda _event: valider())
        champ.focus_set()

    def ajouter_utilisateur(self):
        """Affiche le formulaire d'ajout d'utilisateur dans la zone de droite."""
        bibliotheque, cadre, champs = self.creer_formulaire(
            "Ajouter un utilisateur",
            (("nom", "Nom"), ("identifiant", "Identifiant")),
        )
        if cadre is None:
            return

        message = ctk.CTkLabel(cadre, text="", anchor="w", justify="left")
        message.pack(fill="x", padx=15, pady=10)

        def valider():
            nom = champs["nom"].get().strip()
            identifiant = champs["identifiant"].get().strip()
            if not (nom and identifiant):
                message.configure(text="Nom et identifiant sont obligatoires.")
                return

            if bibliotheque.find_user_by_id(identifiant) is not None:
                message.configure(
                    text=f"L'identifiant {identifiant} est déjà utilisé."
                )
                return

            bibliotheque.add_user(bb.User(nom, identifiant))
            message.configure(text=f"{nom} a été ajouté.")

        ctk.CTkButton(
            cadre,
            text="Ajouter",
            width=160,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=valider,
        ).pack(anchor="w", padx=15, pady=(0, 15))

        champs["nom"].bind("<Return>", lambda _event: valider())
        champs["nom"].focus_set()

    def afficher_statistiques(self):
        """Affiche les compteurs fournis par la classe Library du TP C++."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return

        self.afficher_infos(
            "Statistiques de la bibliothèque",
            (
                f"Livres au total : {bibliotheque.get_total_books()}",
                f"Livres disponibles : {bibliotheque.get_available_book_count()}",
                f"Livres empruntés : {bibliotheque.get_checked_out_book_count()}",
                f"Utilisateurs enregistrés : {bibliotheque.get_total_users()}",
            ),
        )

    def sauvegarder_donnees(self):
        """Écrit les livres et les utilisateurs dans books.txt et users.txt."""
        if self.charger_bibliotheque() is None or self.fichiers is None:
            self.preparer_affichage()
            return

        try:
            reussie = self.fichiers.save_library_data(self.bibliotheque)
        except Exception as erreur:
            self.afficher_infos(
                "Sauvegarder les données",
                (f"Échec de la sauvegarde : {erreur}",),
            )
            return

        if reussie:
            lignes = (
                "Données enregistrées avec succès dans :",
                "books.txt",
                "users.txt",
            )
        else:
            lignes = ("La sauvegarde a échoué.",)
        self.afficher_infos("Sauvegarder les données", lignes)

    def creer_sauvegarde(self):
        """Copie books.txt et users.txt en fichiers .backup (createBackup du TP)."""
        if self.charger_bibliotheque() is None or self.fichiers is None:
            self.preparer_affichage()
            return

        try:
            for nom in ("books.txt.backup", "users.txt.backup"):
                (DONNEES / nom).unlink(missing_ok=True)
            self.fichiers.create_backup()
        except Exception as erreur:
            self.afficher_infos(
                "Créer une sauvegarde",
                (f"Échec de la sauvegarde : {erreur}",),
            )
            return

        self.afficher_infos(
            "Créer une sauvegarde",
            ("Sauvegarde créée :", "books.txt.backup", "users.txt.backup"),
        )

    def afficher_infos(self, titre, lignes):
        """Affiche un encadré d'informations dans la zone de droite de la fenêtre."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return

        cadre = ctk.CTkFrame(self.zone_livres)
        cadre.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(
            cadre, text=titre, font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=15, pady=(12, 5))

        for position, ligne in enumerate(lignes):
            bas = 12 if position == len(lignes) - 1 else 3
            ctk.CTkLabel(cadre, text=ligne, anchor="w", justify="left").pack(
                fill="x", padx=15, pady=(3, bas)
            )

    def quitter(self):
        """Ferme la fenêtre principale."""
        self.destroy()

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
                lambda _event, choix=critere: self.afficher_recherche(choix),
            )
            self.options_recherche[critere] = option

    def afficher_recherche(self, critere):
        """Affiche la recherche par titre ou par auteur dans la zone de droite."""
        bibliotheque = self.preparer_affichage()
        if bibliotheque is None:
            return

        cadre = ctk.CTkFrame(self.zone_livres)
        cadre.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(
            cadre,
            text=f"Rechercher un livre par {critere}",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(12, 5))

        ligne_saisie = ctk.CTkFrame(cadre, fg_color="transparent")
        ligne_saisie.pack(fill="x", padx=15, pady=(5, 12))

        champ = ctk.CTkEntry(ligne_saisie, placeholder_text=f"Texte du {critere}")
        champ.pack(side="left", fill="x", expand=True, padx=(0, 8))

        resultats = ctk.CTkFrame(self.zone_livres, fg_color="transparent")
        resultats.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkButton(
            ligne_saisie,
            text="Rechercher",
            width=110,
            fg_color=VERT,
            hover_color=VERT_SURVOL,
            text_color=BLANC,
            command=lambda: self.rechercher_livres(critere, champ, resultats),
        ).pack(side="left")

        champ.bind(
            "<Return>",
            lambda _event: self.rechercher_livres(critere, champ, resultats),
        )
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

        self.afficher_cartes(
            livres,
            lambda livre: (
                livre.get_title(),
                livre.get_author(),
                f"ISBN {livre.get_isbn()} · "
                + (
                    "disponible"
                    if livre.is_available()
                    else f"emprunté par {self.emprunteur_livre(livre)}"
                ),
            ),
            parent=resultats,
        )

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
            self.fichiers = bb.FileManager(
                str(DONNEES / "books.txt"), str(DONNEES / "users.txt")
            )
            if not self.fichiers.load_library_data(bibliotheque):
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
