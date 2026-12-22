"""Explicit opt-in Gemini end-to-end smoke test using only a synthetic PDF."""

import argparse
from folio import config
from scripts.benchmark import FILES
from folio.provider import Gemini
from folio.index import Library
from folio.rag import answer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-gemini",
        action="store_true",
        help="Send synthetic text to Google. Check your project's billing and quota first.",
    )
    if not parser.parse_args().run_gemini or not config.KEY:
        parser.error("Requires --run-gemini and GEMINI_API_KEY")
    provider = Gemini(config.KEY)
    library = Library(provider, 1000, 120)
    library.add("atlas.pdf", FILES["atlas.pdf"])
    question = "What is the Atlas budget in euros? Use digits."
    hits = library.search(question, 1)
    result = answer(question, hits, provider)
    print(result)
    if not hits or hits[0].page != 2 or "420" not in result or "[1]" not in result:
        raise SystemExit("Failed: expected 420 and a citation to page 2.")
    print("PASS: Atlas budget retrieved and cited on page 2.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Evaluation stopped ({type(error).__name__})") from None
