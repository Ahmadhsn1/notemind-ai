import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from math import log
from pathlib import Path


def tokens(text):
    return re.findall(r"[^\W\d_]+", text.casefold())


def read_dataset(path):
    train, test = [], []
    seen = set()
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"split", "tag", "text"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain split, tag, and text columns")
        for row in reader:
            split = row["split"]
            tag = (row["tag"] or "").strip()
            words = tokens(row["text"] or "")
            if split not in {"train", "test"} or not tag or not words:
                raise ValueError(f"Invalid dataset row at line {reader.line_num}")
            key = tuple(words)
            if key in seen:
                raise ValueError(f"Duplicate note at line {reader.line_num}")
            seen.add(key)
            (train if split == "train" else test).append((tag, words))
    train_tags = {tag for tag, _ in train}
    if len(train_tags) < 2 or train_tags != {tag for tag, _ in test}:
        raise ValueError("Training and test sets must contain the same two or more tags")
    return train, test


def fit(rows):
    tag_counts = Counter(tag for tag, _ in rows)
    word_counts = defaultdict(Counter)
    for tag, words in rows:
        word_counts[tag].update(words)
    vocabulary = sorted({word for counts in word_counts.values() for word in counts})
    model = {}
    for tag in sorted(tag_counts):
        counts = word_counts[tag]
        denominator = counts.total() + len(vocabulary)
        model[tag] = {
            "prior": log(tag_counts[tag] / len(rows)),
            "default": -log(denominator),
            "weights": {word: log((count + 1) / denominator) for word, count in counts.items()},
        }
    return {"vocabulary": vocabulary, "tags": model}


def rank(model, words):
    vocabulary = set(model["vocabulary"])
    counts = Counter(word for word in words if word in vocabulary)
    scores = {}
    for tag, params in model["tags"].items():
        scores[tag] = params["prior"] + sum(
            counts[word] * params["weights"].get(word, params["default"])
            for word in counts
        )
    return sorted(scores, key=lambda tag: (-scores[tag], tag))


def evaluate(model, train, test):
    majority_tag = Counter(tag for tag, _ in train).most_common(1)[0][0]
    actual = Counter(tag for tag, _ in test)
    predicted = Counter()
    true_positive = Counter()
    for tag, words in test:
        prediction = rank(model, words)[0]
        predicted[prediction] += 1
        if prediction == tag:
            true_positive[tag] += 1
    return {
        "train_notes": len(train),
        "test_notes": len(test),
        "accuracy": true_positive.total() / len(test),
        "majority_accuracy": actual[majority_tag] / len(test),
        "macro_f1": sum(
            2 * true_positive[tag] / (actual[tag] + predicted[tag]) for tag in actual
        ) / len(actual),
    }


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate a NoteMind tag classifier")
    parser.add_argument("--dataset", type=Path, default=Path(__file__).with_name("sample_notes.csv"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("artifacts"))
    args = parser.parse_args()
    try:
        train, test = read_dataset(args.dataset)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    model = fit(train)
    metrics = evaluate(model, train, test)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in (("model", model), ("metrics", metrics)):
        (args.output / f"{name}.json").write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
