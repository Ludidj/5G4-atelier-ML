"""Interface graphique du gestionnaire de bibliothèque."""

import customtkinter as ctk


class Fenetre(ctk.CTk):
    """Fenêtre principale de l'application."""

    def __init__(self):
        super().__init__()
        self.title("Gestionnaire de bibliothèque")
        self.geometry("1000x700")


if __name__ == "__main__":
    app = Fenetre()
    app.mainloop()
