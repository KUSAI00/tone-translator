"""Translates 10 sentences in every mode and saves them in results.md.

uv run test_tones.py      (all 10 sentences)
uv run test_tones.py 1    (only the first one)
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import translate_v3

from translation import characters_used, translate_advanced, translate_classic

SENTENCES = [
    "hi how are you",
    "i was going to buy some bread, milk, and sugar from the supermarket",
    "can you help me with this?",
    "sorry i'm late, the bus didn't come",
    "thank you for your help yesterday",
    "what are you doing tonight?",
    "please send me the report before Friday",
    "i don't agree with you",
    "this food is really good",
    "i can't come to the meeting tomorrow because i'm sick",
]
TONES = ["formal", "informal", "simple", "cool"]


class RecordingClient:
    """Passes requests to Google and remembers the reply before it is cleaned."""

    def __init__(self):
        self.client = translate_v3.TranslationServiceClient()

    def translate_text(self, **options):
        response = self.client.translate_text(**options)
        self.reply = response.translations[0].translated_text
        return response


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()
    project = os.environ["GOOGLE_CLOUD_PROJECT"]
    client = RecordingClient()
    count = int(sys.argv[1]) if len(sys.argv) > 1 else len(SENTENCES)
    lines = []

    for sentence in SENTENCES[:count]:
        lines += [f"\n### {sentence}\n", "| Mode | Translation | Google's reply, if the note came back |", "|---|---|---|"]
        classic = translate_classic(client, project, sentence, "en", "it")
        lines.append(f"| Classic | {classic} | |")
        for tone in TONES:
            clean = translate_advanced(client, project, sentence, "en", "it", tone)
            leftover = client.reply if client.reply.strip() != clean else ""
            lines.append(f"| {tone.capitalize()} | {clean} | {leftover} |")

    results = "# English to Italian\n" + "\n".join(lines) + "\n"
    Path("results.md").write_text(results, encoding="utf-8")
    print(results)
    print(f"{characters_used():,} characters used this month")


if __name__ == "__main__":
    main()
