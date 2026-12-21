"""Offline retrieval evaluation. Never contacts a provider."""

from statistics import median
from time import perf_counter
import re
import tracemalloc
import numpy as np
from benchmark import pdf
from documents import extract
from index import Library

CORPUS = {
    "plans.pdf": [
        "The annual project budget and launch costs are under review.",
        "Atlas launch was delayed until June.",
        "The annual project budget for Orion is 500 euros.",
        "Atlas budget: 420 euros.",
        "Orion launch: March.",
        "Orion lead: Ada.",
    ],
    "fr.pdf": [
        "Le projet Atlas prévoit un lancement en juin.",
        "Le budget du projet Orion est de 500 euros.",
        "Le responsable du projet Atlas est René.",
        "Dépôt des dossiers: Lyon.",
        "Échéance: septembre.",
    ],
    "updates.pdf": [
        "The annual project budget and launch are discussed by the committee.",
        "Atlas budget: 430 euros after revision.",
    ],
    "archive.pdf": [
        f"Archive {i} annual project budget launch costs review. " * 6
        for i in range(40)
    ],
}
P, F, U = "plans.pdf", "fr.pdf", "updates.pdf"
CASES = [
    ("What is the annual project budget for Atlas?", {(P, 4), (U, 2)}),
    ("Orion launch", {(P, 5)}),
    ("Who leads Orion?", {(P, 6)}),
    ("Qui est responsable du projet Atlas ?", {(F, 3)}),
    ("Quand est prévu le lancement Atlas ?", {(F, 1)}),
    ("Où déposer les dossiers ?", {(F, 4)}),
    ("Échéance", {(F, 5)}),
    ("Atlas budget revision", {(U, 2)}),
    ("Compare Atlas and Orion launch", {(P, 2), (P, 5)}),
    ("Who is in charge of the team?", {(P, 6)}),
    ("Quel est le budget du projet Orion ?", {(F, 2), (P, 3)}),
    ("Atlas budget", {(P, 4), (U, 2)}),
]
NEGATIVE = [
    "rainfall forecast",
    "Atlas population",
    "température demain",
    "Orion weather",
]


def old(text: str) -> set[str]:
    return set(re.findall(r"\w{2,}", text.casefold())) - set(
        "the is are in what of for and to le la les des de du un une est quel quelle en et".split()
    )


def timing(fn, n=100):
    values = []
    for _ in range(n):
        start = perf_counter()
        fn()
        values.append((perf_counter() - start) * 1000)
    return tuple(
        round(x, 4) for x in (median(values), sorted(values)[int(0.95 * n) - 1])
    )


def quality(search, k):
    recall = []
    rr = []
    for q, gold in CASES:
        found = [(c.name, c.page) for c in search(q, k)]
        recall.append(len(set(found) & gold) / len(gold))
        rr.append(next((1 / i for i, key in enumerate(found, 1) if key in gold), 0))
    return (
        round(sum(recall) / len(recall), 3),
        round(sum(rr) / len(rr), 3),
        sum(not search(q, k) for q in NEGATIVE),
    )


class Synthetic:
    def embed(self, texts):
        return np.random.default_rng(42).standard_normal(
            (len(texts), 1024), dtype=np.float32
        )


def main():
    lib = Library(None, 1000, 120)
    for name, pages in CORPUS.items():
        lib.add(name, pdf(*pages))
    chunks = [c for d in lib.docs.values() for c in d.chunks]

    def baseline(q, k):
        words = old(q)
        pairs = [(len(words & old(c.text)), c) for c in chunks]
        return [c for score, c in sorted(pairs, key=lambda x: -x[0]) if score][:k]

    for search in (baseline, lib.search):
        print(
            search.__name__,
            [quality(search, k) for k in (1, 3, 5)],
            timing(lambda: search(CASES[0][0], 3)),
        )
    for count in (30, 300, 1500):
        files = {
            f"{i}.pdf": pdf(
                *(
                    f"Atlas record {i} page {j}. " + "annual review " * 15
                    for j in range(min(count, 300))
                )
            )
            for i in range((count + 299) // 300)
        }

        def parse():
            return [extract(n, b, 1000, 120) for n, b in files.items()]

        print(count, "parse", timing(parse, 5)[0])
        for encoder in (None, Synthetic()):

            def build():
                library = Library(encoder, 1000, 120)
                for n, b in files.items():
                    library.add(n, b)
                return library

            elapsed = timing(build, 5)[0]
            tracemalloc.start()
            library = build()
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            assert sum(len(d.chunks) for d in library.docs.values()) == count
            print(
                count,
                "vector" if encoder else "BM25",
                "build",
                elapsed,
                "MiB",
                round(current / 2**20, 2),
                round(peak / 2**20, 2),
                "search",
                timing(lambda: library.search("Atlas record", 3)),
            )


if __name__ == "__main__":
    main()
