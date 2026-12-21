"""Explicit opt-in only. Sends synthetic data to Mistral and may incur costs."""

import argparse
from time import perf_counter
import config
from benchmark import pdf
from evaluate import CORPUS, CASES, NEGATIVE
from index import Library
from provider import Mistral
from rag import answer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid-mistral", action="store_true")
    args = parser.parse_args()
    if not args.allow_paid_mistral or not config.KEY:
        parser.error("Requires --allow-paid-mistral and MISTRAL_API_KEY")
    provider = Mistral(config.KEY)
    library = Library(provider, 1000, 120)
    start = perf_counter()
    for name, pages in CORPUS.items():
        library.add(name, pdf(*pages))
    print("Index seconds", perf_counter() - start)
    for question, gold in CASES + [(q, set()) for q in NEGATIVE]:
        start = perf_counter()
        hits = library.search(question, 3)
        retrieved = perf_counter()
        result = answer(question, hits, provider)
        print(
            question,
            "retrieval s",
            retrieved - start,
            "generation s",
            perf_counter() - retrieved,
        )
        print("expected", gold, "retrieved", [(c.name, c.page) for c in hits])
        print(result)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Evaluation stopped ({type(error).__name__})") from None
