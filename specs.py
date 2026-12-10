import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger(__name__)

AGENTS = {
    "Supervisor": {
        "inputs": "user request, task status",
        "outputs": "subtasks, assignments, consolidated result",
        "tools": "handoff to specialists, shared state",
        "limits": "never answers domain questions itself, never edits the official schedule",
        "done": "all subtasks done or escalated, report produced",
    },
    "Document Agent": {
        "inputs": "search query",
        "outputs": "passages with source file and version",
        "tools": "rechercher_documents (module documents)",
        "limits": "read-only, no invented content, says 'not found'",
        "done": "passages returned with sources, or explicit absence",
    },
    "Planning & Course Agent": {
        "inputs": "course names, days",
        "outputs": "hours per course, total, conflicts",
        "tools": "Course_Search, Calculator, Schedule_Checker",
        "limits": "structured data only, no OCR",
        "done": "3 volumes + total + Monday/Tuesday conflicts computed",
    },
    "Multimodal / OCR Agent": {
        "inputs": "scanned schedule image",
        "outputs": "raw text + structured slots (course, day, start, end)",
        "tools": "vision LLM (OCR)",
        "limits": "unreadable value = unknown, never guessed",
        "done": "raw text and slots stored, uncertain fields flagged",
    },
    "Validation Agent": {
        "inputs": "documents + structured data + OCR results",
        "outputs": "contradictions, provenance, validation request",
        "tools": "comparison rules, escalation",
        "limits": "never modifies a source, needs human approval",
        "done": "every slot compared and labelled",
    },
    "Reporter Agent": {
        "inputs": "validated results",
        "outputs": "final report",
        "tools": "Report_Generator",
        "limits": "reports only validated or flagged facts",
        "done": "report contains hours, conflicts, OCR, divergences, pending approvals",
    },
}

if __name__ == "__main__":
    log.info("Start: agent specifications")
    for name, spec in AGENTS.items():
        log.info("%s | %s", name, spec)
    log.info("End")