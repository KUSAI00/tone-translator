"""Translates with Google, adding a tone note and removing it from the result."""

import json
import re
from datetime import date
from pathlib import Path
from threading import Lock

# The LLM costs $10 per million characters sent and $10 per million received,
# so this limit (sent + received) keeps the cost under about $0.20 a month.
MONTHLY_LIMIT = 20_000
USAGE_FILE = Path(__file__).parent / "usage.json"
lock = Lock()

BRACKETS = re.compile(r"[ \t]*[(（][^()（）]*[)）]")
STARS = re.compile(r"[*＊]\s*[*＊]")


class LimitReached(Exception):
    pass


def add_note(text, tone):
    return f"{text} (** make it {tone})"


def remove_note(output, source):
    """Remove the note if it came back translated, e.g. "(** formale)".

    Brackets the user wrote are kept: a note is only removed if the output has
    more of them than the source.
    """
    brackets = list(BRACKETS.finditer(output))
    starred = [b for b in brackets if STARS.search(b[0])]
    note = None
    if len(starred) > len(STARS.findall(source)):
        note = starred[-1]
    elif len(brackets) > len(BRACKETS.findall(source)):
        # Google sometimes drops the stars. Only trust that at the very end.
        if not output[brackets[-1].end():].strip(" .。"):
            note = brackets[-1]
    if not note:
        return output.strip()

    before, after = output[: note.start()], output[note.end() :]
    if before.endswith((".", "!", "?", "。", "！", "？", "؟")):
        after = after.lstrip(".。")  # avoid "Come sta?."
    return (before + after).strip()


def translate_classic(client, project, text, source, target):
    """Google's standard model: free for the first 500,000 characters a month."""
    return _translate(client, project, "nmt", text, source, target)


def translate_advanced(client, project, text, source, target, tone):
    """Google's Translation LLM, which reacts to the tone note."""
    message = add_note(text, tone)
    with lock:
        used = characters_used()
        if used + len(message) * 4 > MONTHLY_LIMIT:  # leave room for the reply
            raise LimitReached(f"Monthly limit reached: {used:,} of {MONTHLY_LIMIT:,} characters used.")
        output = _translate(client, project, "translation-llm", message, source, target)
        used += len(message) + len(output)
        USAGE_FILE.write_text(json.dumps({"month": this_month(), "characters": used}))
    return remove_note(output, text)


def characters_used():
    if not USAGE_FILE.exists():
        return 0
    usage = json.loads(USAGE_FILE.read_text())
    return usage["characters"] if usage["month"] == this_month() else 0


def this_month():
    return date.today().strftime("%Y-%m")


def _translate(client, project, model, text, source, target):
    parent = f"projects/{project}/locations/us-central1"
    response = client.translate_text(
        request={
            "parent": parent,
            "model": f"{parent}/models/general/{model}",
            "contents": [text],
            "mime_type": "text/plain",
            "source_language_code": source,
            "target_language_code": target,
        },
        retry=None,
        timeout=30,
    )
    return response.translations[0].translated_text
