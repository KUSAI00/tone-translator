"""The web page. Start it with: uv run app.py"""

import os

from dotenv import load_dotenv
from flask import Flask, request, send_file
from google.api_core.exceptions import GoogleAPIError
from google.auth.exceptions import GoogleAuthError
from google.cloud import translate_v3

from translation import LimitReached, translate_advanced, translate_classic

MAX_CHARACTERS = 1000

load_dotenv()
app = Flask(__name__, static_folder=None)
app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1"]  # other websites can't use your account


@app.get("/")
def page():
    return send_file("index.html")


@app.post("/translate")
def translate():
    data = request.get_json()
    text = data["text"].strip()
    if not 0 < len(text) <= MAX_CHARACTERS:
        return {"error": f"Enter between 1 and {MAX_CHARACTERS} characters."}, 400

    try:
        client = translate_v3.TranslationServiceClient()
        project = os.environ["GOOGLE_CLOUD_PROJECT"]
        if data["model"] == "classic":
            result = translate_classic(client, project, text, data["from"], data["to"])
        else:
            result = translate_advanced(client, project, text, data["from"], data["to"], data["tone"])
    except LimitReached as error:
        return {"error": str(error)}, 429
    except (GoogleAPIError, GoogleAuthError) as error:
        app.logger.error(error)
        return {"error": "Google could not translate this. The terminal shows why."}, 502
    return {"translation": result}


if __name__ == "__main__":
    if not os.getenv("GOOGLE_CLOUD_PROJECT"):
        raise SystemExit("Add GOOGLE_CLOUD_PROJECT=your-project-id to the .env file.")
    app.run(port=8000)
