# Multi-Agent Pedagogical Assistant

A multi-agent system built with **LangGraph** and **Gemini** that prepares a teaching report: it searches course documents, computes teaching hours, checks schedule conflicts, reads a scanned schedule (OCR), compares the sources and asks for human approval before any change.

## Architecture

```mermaid
flowchart LR
    U[User / voice] --> S[Supervisor]
    S -->|handoff| D[Document Agent]
    S --> P[Planning & Course Agent]
    S -->|contract net| O[Multimodal / OCR Agent]
    D --> V[Validation Agent]
    P --> V
    O --> V
    V --> R[Reporter Agent]
    R --> U
    P -. MCP .- M[(course-tools server)]
```

- Centralised supervisor, parallel workers, shared state, persistent session summary
- Inter-agent messages (REQUEST / INFORM / FAILURE) with context and correlation IDs
- Retry then escalation when an agent fails, no infinite loop
- Late fusion: structured data, documents and OCR compared with provenance
- Sensitive actions (replace schedule, notifications) blocked without approval
- Extras: MCP server, classroom sensor agent, voice (ASR + TTS), video key events

## Requirements

- Python 3.12+
- A Gemini API key in a `.env` file: `GEMINI_API_KEY=your_key`

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
python graph.py        # full run + failure scenario
python tests.py        # 8 end-to-end scenarios
python compare.py      # single-agent vs multi-agent
python mcp_client.py   # tools exposed through MCP
python sensor.py       # classroom sensors + contextual alert
python voice.py        # spoken request and spoken answer
python video.py        # key events from video.mp4
```

Place a scanned schedule as `planning.png` (and a short `video.mp4`) at the project root. Logs go to `app.log`.

## Result

Hours: 18 h + 16 h + 15 h = 49 h. Monday conflict detected between two courses. Divergences between the structured schedule, the documents and the scanned schedule are reported with their source and wait for human validation.

## License

MIT, see [LICENSE](LICENSE).
