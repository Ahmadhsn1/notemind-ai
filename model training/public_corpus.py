"""Train a reproducible Naive Bayes benchmark on either public intent corpus."""

import argparse
import io
import json
import tarfile
from collections import Counter
from hashlib import file_digest
from itertools import batched
from pathlib import Path

from joblib import dump
from sklearn import __version__ as sklearn_version
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.metrics import classification_report
from sklearn.naive_bayes import MultinomialNB


SMOOTHING = (0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
SOURCES = {
    "massive": {
        "name": "MASSIVE 1.1 by Alexa AI / Amazon Science (FitzGerald et al.)",
        "url": "https://github.com/alexa/massive",
    },
    "clinc150": {
        "name": "CLINC150 by Larson et al., via UCI Machine Learning Repository",
        "url": "https://doi.org/10.24432/C5MP58",
    },
}


def massive_rows(path):
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.endswith(".jsonl"):
                continue
            with io.TextIOWrapper(archive.extractfile(member), encoding="utf-8") as stream:
                for line in stream:
                    row = json.loads(line)
                    yield row["partition"], row["utt"], row["intent"]


def clinc_rows(path):
    corpus = json.loads(path.read_text(encoding="utf-8"))
    for partition in ("train", "val", "test"):
        for text, label in corpus[partition]:
            yield partition, text, label


def read_corpus(dataset, path):
    rows = massive_rows(path) if dataset == "massive" else clinc_rows(path)
    splits = {name: [] for name in ("train", "validation", "test")}
    for partition, text, label in rows:
        partition = {"val": "validation", "dev": "validation"}.get(partition, partition)
        if partition not in splits:
            raise ValueError(f"Unexpected dataset split {partition!r}")
        splits[partition].append((text, label))
    if any(not entries for entries in splits.values()):
        raise ValueError("The corpus must have train, validation, and test examples")

    # Give holdouts precedence when identical text occurs in several splits.
    seen = set()
    for partition in ("test", "validation", "train"):
        distinct = []
        for text, label in splits[partition]:
            normalized = " ".join(text.casefold().split())
            if normalized and normalized not in seen:
                seen.add(normalized)
                distinct.append((text, label))
        splits[partition] = distinct

    labels = {label for _, label in splits["train"]}
    if len(labels) < 2:
        raise ValueError("Training requires at least two labels after deduplication")
    for partition in ("validation", "test"):
        entries = splits[partition]
        if not entries or {label for _, label in entries} - labels:
            raise ValueError(f"{partition} is empty or has unseen labels after deduplication")
    return splits, sorted(labels)


def run(dataset, path, day, output):
    splits, labels = read_corpus(dataset, path)
    analyzer, ngrams = ("word", (1, 2)) if day <= 7 else ("char", (3, 4))
    alpha = SMOOTHING[(day - 1) % len(SMOOTHING)]
    vectorizer = HashingVectorizer(
        analyzer=analyzer,
        ngram_range=ngrams,
        n_features=2**16,
        alternate_sign=False,
        norm=None,
    )
    model = MultinomialNB(alpha=alpha)
    for batch in batched(splits["train"], 8192):
        texts, targets = zip(*batch)
        model.partial_fit(vectorizer.transform(texts), targets, classes=labels)

    partition = "test" if day == 14 else "validation"
    actual, predicted = [], []
    for batch in batched(splits[partition], 8192):
        texts, targets = zip(*batch)
        actual.extend(targets)
        predicted.extend(model.predict(vectorizer.transform(texts)).tolist())
    majority = Counter(label for _, label in splits["train"]).most_common(1)[0][0]
    with path.open("rb") as source:
        checksum = file_digest(source, "sha256").hexdigest()
    report = {
        "dataset": {**SOURCES[dataset], "license": LICENSE, "sha256": checksum},
        "campaign_day": day,
        "sklearn_version": sklearn_version,
        "features": {"analyzer": analyzer, "ngram_range": ngrams, "alpha": alpha},
        "counts_after_deduplication": {name: len(entries) for name, entries in splits.items()},
        "evaluated_on": partition,
        "majority_accuracy": actual.count(majority) / len(actual),
        "scores": classification_report(actual, predicted, output_dict=True, zero_division=0),
    }
    output.mkdir(parents=True, exist_ok=True)
    dump({"vectorizer": vectorizer, "model": model}, output / "model.joblib", compress=3)
    (output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=SOURCES, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--day", type=int, choices=range(1, 15), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.dataset, args.input, args.day, args.output)
    scores = report["scores"]
    print(f"Rows after deduplication: {report['counts_after_deduplication']}")
    print(f"Split: {report['evaluated_on']}")
    print(f"Accuracy: {scores['accuracy']:.4f}")
    print(f"Macro F1: {scores['macro avg']['f1-score']:.4f}")


if __name__ == "__main__":
    main()
