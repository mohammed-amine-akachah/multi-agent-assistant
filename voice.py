import base64
import logging

import pyttsx3
import sounddevice as sd
import soundfile as sf
from langchain_core.messages import HumanMessage

from ask import llm
from graph import run
from sensor import save_to_shared_memory

log = logging.getLogger(__name__)

RATE = 16000
SECONDS = 6


def record(path="request.wav"):
    log.info("Recording %d s from microphone...", SECONDS)
    audio = sd.rec(int(SECONDS * RATE), samplerate=RATE, channels=1)
    sd.wait()
    sf.write(path, audio, RATE)
    log.info("Audio saved: %s", path)
    return path


def transcribe(path):
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    msg = HumanMessage(content=[
        {"type": "text", "text": "Transcribe this audio exactly. Return only the transcription."},
        {"type": "audio", "base64": data, "mime_type": "audio/wav"},
    ])
    text = llm.invoke([msg]).text.strip()
    log.info("ASR transcription: %s", text)
    return text


def speak(text, path="answer.wav"):
    engine = pyttsx3.init()
    engine.save_to_file(text, path)
    engine.say(text)
    engine.runAndWait()
    log.info("TTS answer saved: %s", path)


if __name__ == "__main__":
    log.info("Start: voice request")
    try:
        transcript = transcribe(record())
        final = run(transcript, image="planning.png")
        v = final["results"]["T-validation"]["data"]
        hours = final["results"].get("T-hours", {}).get("data") or {}
        answer = (f"Total teaching volume: {hours.get('total', 'unknown')} hours. "
                  f"{len(v['pending_human_validation'])} items are waiting for the program manager's approval.")
        log.info("Answer: %s", answer)
        speak(answer)
        save_to_shared_memory("voice", {"transcript": transcript, "answer": answer})
    except Exception:
        log.exception("Voice error")
    log.info("End")