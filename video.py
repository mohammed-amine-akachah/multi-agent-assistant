import base64
import json
import logging

from langchain_core.messages import HumanMessage

from ask import llm
from messages import message
from sensor import save_to_shared_memory

log = logging.getLogger(__name__)

PROMPT = """Watch this short video. Return ONLY JSON, no other text:
{"summary": "one sentence", "key_events": [{"timestamp": "mm:ss", "description": "what happens"}]}
Give at least two key frames or events. Never invent what is not visible."""


def analyse_video(path):
    log.info("Video analysis start: %s", path)
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    msg = HumanMessage(content=[
        {"type": "text", "text": PROMPT},
        {"type": "video", "base64": data, "mime_type": "video/mp4"},
    ])
    text = llm.invoke([msg]).text.strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    result = json.loads(text)
    for e in result["key_events"]:
        log.info("Key event %s: %s", e["timestamp"], e["description"])
    return result


if __name__ == "__main__":
    log.info("Start: video analysis")
    try:
        result = analyse_video("video.mp4")
        msg = message("Multimodal / OCR Agent", "Supervisor", "INFORM", "video-session",
                      {"source": "video.mp4", **result})
        save_to_shared_memory("video", msg)
    except Exception:
        log.exception("Video error")
    log.info("End")