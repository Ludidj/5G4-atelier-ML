"""Smoke test du module pybind11, sur une copie temporaire des donnees du TP."""

import shutil
import tempfile
from pathlib import Path

import bibliotheque_binding as bb

DATA = Path(__file__).resolve().parent.parent / "agent" / "data"


def main():
    with tempfile.TemporaryDirectory() as dossier:
        dossier = Path(dossier)
        for nom in ("books.txt", "users.txt"):
            shutil.copy(DATA / nom, dossier / nom)

        bibliotheque = bb.Library()
        fichiers = bb.FileManager(str(dossier / "books.txt"), str(dossier / "users.txt"))
        assert fichiers.load_library_data(bibliotheque)

        print("Livres :", bibliotheque.get_total_books())
        print("Disponibles :", bibliotheque.get_available_book_count())
        print("Empruntes :", bibliotheque.get_checked_out_book_count())
        print("Utilisateurs :", bibliotheque.get_total_users())

        livre = bibliotheque.find_book_by_isbn("9782070612758")
        print("Exemple :", livre.get_title(), "-", livre.get_author())
        print("Recherche Hugo :",
              [b.get_title() for b in bibliotheque.search_books_by_author("hugo")])

        assert bibliotheque.check_out_book("9782070612758", "USR015")
        assert not livre.is_available()
        assert bibliotheque.return_book("9782070612758")
        assert livre.is_available()
        assert fichiers.save_library_data(bibliotheque)
        print("OK")


if __name__ == "__main__":
    main()
