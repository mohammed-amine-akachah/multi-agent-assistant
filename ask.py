import logging
import os
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from agent_config import SYSTEM_PROMPT
from knowledge import charger_documents

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
)

load_dotenv()
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=os.getenv("GEMINI_API_KEY"),
)


def construire_prompt(consigne=""):
    docs = "\n\n".join(f"=== DOCUMENT : {nom} ===\n{texte}" for nom, texte in charger_documents().items())
    return f"{SYSTEM_PROMPT}\n\nDocuments du module :\n{docs}\n\n{consigne}"


def poser(question, consigne=""):
    logging.info("Question : %s", question)
    r = llm.invoke([SystemMessage(content=construire_prompt(consigne)), HumanMessage(content=question)])
    logging.info("Réponse :\n%s", r.text)
    return r.text


if __name__ == "__main__":
    logging.info("Début")
    QUESTIONS = [
        "Comment est évalué le module ?",
        "Quelle est la pénalité si je rends mon TP en retard ?",
        "Où et quand a lieu l'examen final ?",
        "Les documents sont-ils autorisés à l'examen ?",
    ]
    try:
        for q in QUESTIONS:
            poser(q)
    except Exception:
        logging.exception("Erreur")
    logging.info("Fin")