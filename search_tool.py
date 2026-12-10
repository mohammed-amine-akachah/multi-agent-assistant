import logging
import unicodedata
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from agent_config import SYSTEM_PROMPT
from knowledge import charger_documents
from ask import llm


def normaliser(texte):
    return unicodedata.normalize("NFD", texte.lower()).encode("ascii", "ignore").decode()


@tool
def rechercher_documents(requete: str) -> str:
    """Recherche des mots-clés dans les documents du module et renvoie les passages trouvés avec le nom du document."""
    mots = [m for m in normaliser(requete).split() if len(m) > 3]
    trouves = []
    for nom, texte in charger_documents().items():
        for ligne in texte.splitlines():
            if any(m in normaliser(ligne) for m in mots):
                trouves.append(f"[{nom}] {ligne.strip()}")
    return "\n".join(trouves) or "aucun passage"


def demander(question):
    outils = llm.bind_tools([rechercher_documents])
    messages = [
        SystemMessage(content=SYSTEM_PROMPT + "\n\nUtilise l'outil rechercher_documents pour trouver les passages avant de répondre."),
        HumanMessage(content=question),
    ]
    logging.info("Question : %s", question)
    r = outils.invoke(messages)
    messages.append(r)
    for appel in r.tool_calls:
        resultat = rechercher_documents.invoke(appel["args"])
        logging.info("Outil appelé : %s %s", appel["name"], appel["args"])
        logging.info("Passages récupérés :\n%s", resultat)
        messages.append(ToolMessage(content=resultat, tool_call_id=appel["id"]))
    final = outils.invoke(messages)
    logging.info("Réponse :\n%s", final.text)


if __name__ == "__main__":
    logging.info("Début : outil de recherche dans les documents")
    try:
        demander("Quelle est la pénalité de retard pour un TP ?")
    except Exception:
        logging.exception("Erreur")
    logging.info("Fin")