"""Smallest possible call to the Gemini API with the official Python SDK.

Run:  python quickstart.py
Needs GEMINI_API_KEY in your environment (or in a .env file).
"""

import os
import sys

from dotenv import load_dotenv
from google import genai


def main() -> None:
    load_dotenv()  # optional: reads .env
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        sys.exit("GEMINI_API_KEY is not set. See README.md, step 2.")

    client = genai.Client()  # picks up GEMINI_API_KEY

    interaction = client.interactions.create(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        input="Explain AI in one line",
    )
    print(interaction.output_text)


if __name__ == "__main__":
    main()
