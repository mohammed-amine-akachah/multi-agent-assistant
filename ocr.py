import base64
import json
import logging

from langchain_core.messages import HumanMessage

from ask import llm

log = logging.getLogger(__name__)

PROMPT = """Read this scanned course schedule. Return ONLY JSON, no other text:
{"raw_text": "all the text you read, line by line",
 "slots": [{"course": "name", "day": "day in English", "start": number or null, "end": number or null,
            "uncertain": ["names of fields you could not read clearly"]}]}
Hours as numbers (10 or 10.5). Never guess an unreadable value: put null and list the field in "uncertain"."""


def extract_schedule(path):
    log.info("OCR start: %s", path)
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
    msg = HumanMessage(content=[
        {"type": "text", "text": PROMPT},
        {"type": "image_url", "image_url": f"data:{mime};base64,{data}"},
    ])
    text = llm.invoke([msg]).text.strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    result = json.loads(text)
    log.info("OCR raw text:\n%s", result["raw_text"])
    for slot in result["slots"]:
        log.info("OCR slot: %s", slot)
    return result


if __name__ == "__main__":
    log.info("Start: OCR test")
    try:
        extract_schedule("planning.png")
    except Exception:
        log.exception("OCR error")
    log.info("End")