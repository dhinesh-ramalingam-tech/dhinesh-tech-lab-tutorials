"""Smallest possible call to the Groq API with the official Python SDK.

Run:  python quickstart.py
Needs GROQ_API_KEY in your environment (or in a .env file).
"""

import os
import sys

from dotenv import load_dotenv
from groq import Groq


def main() -> None:
    load_dotenv()  # optional: reads .env
    if not os.getenv("GROQ_API_KEY"):
        sys.exit("GROQ_API_KEY is not set. See README.md, step 2.")

    client = Groq()  # picks up GROQ_API_KEY

    completion = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        messages=[{"role": "user", "content": "Explain AI in one line"}],
    )
    print(completion.choices[0].message.content)


if __name__ == "__main__":
    main()
