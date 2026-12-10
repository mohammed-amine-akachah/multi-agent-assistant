import logging
from pathlib import Path

DOSSIER = Path("documents")


def charger_documents():
    return {
        f.name: f.read_text(encoding="utf-8-sig")
        for f in sorted(DOSSIER.glob("*.txt"))
    }


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
    )
    logging.info("Début : chargement des documents")
    for nom, texte in charger_documents().items():
        logging.info("Document chargé : %s (%d caractères)", nom, len(texte))
    logging.info("Fin")