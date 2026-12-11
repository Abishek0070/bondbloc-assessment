"""Deterministic scoring against the independently authored receipt labels."""
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean

from receipt import (
    HEADER_FIELDS, ITEM_FIELDS, MONEY_TOLERANCE, Receipt, decimal, normalize, normalize_date,
)

MONEY_FIELDS = {"subtotal", "tax", "discount", "total", "unit_price", "amount"}


def equal(expected, actual, field):
    if expected is None or actual is None:
        return expected is actual
    if field in MONEY_FIELDS:
        return abs(decimal(expected) - decimal(actual)) <= MONEY_TOLERANCE
    if field == "quantity":
        return decimal(expected) == decimal(actual)
    if field == "date":
        normalized = normalize_date(expected)
        return normalized is not None and normalized == normalize_date(actual)
    return " ".join(expected.casefold().split()) == " ".join(actual.casefold().split())


def matching(expected, actual):
    """Find a maximum one-to-one matching of rows that agree on every item field."""
    owner = {}

    def assign(expected_index, visited):
        for index, item in enumerate(actual):
            if index in visited or not all(
                equal(expected[expected_index][field], item[field], field) for field in ITEM_FIELDS
            ):
                continue
            visited.add(index)
            if index not in owner or assign(owner[index], visited):
                owner[index] = expected_index
                return True
        return False

    for index in range(len(expected)):
        assign(index, set())
    return {expected_index: actual_index for actual_index, expected_index in owner.items()}


def score(expected, actual):
    rows = []
    for field in HEADER_FIELDS:
        value = actual[field] if actual is not None else None
        rows.append((field, expected[field], value, actual is not None and equal(expected[field], value, field)))
    wanted = expected["items"] or []
    found = (actual or {}).get("items") or []
    pairs = matching(wanted, found)
    true_positives = len(pairs)
    used = set(pairs.values())

    # Align remaining rows by name for field-level diagnostics only.
    for index, item in enumerate(wanted):
        if index in pairs or item["name"] is None:
            continue
        partner = next((i for i, candidate in enumerate(found)
                        if i not in used and equal(item["name"], candidate["name"], "name")), None)
        if partner is not None:
            pairs[index] = partner
            used.add(partner)

    for index, item in enumerate(wanted):
        partner = found[pairs[index]] if index in pairs else None
        for field in ITEM_FIELDS:
            value = partner[field] if partner is not None else None
            rows.append((f"item.{field}", item[field], value,
                         partner is not None and equal(item[field], value, field)))
    for index, item in enumerate(found):
        if index not in used:
            rows.extend((f"item.{field}", None, item[field], False) for field in ITEM_FIELDS)
    return rows, true_positives, len(found), len(wanted)


def percent(count, total):
    return round(100 * count / total, 2) if total else None


def benchmark(root, model, metadata_fn, extract, environment, config):
    labels = json.loads((root / "ground_truth.json").read_text(encoding="utf-8"))
    truth = {name: normalize(Receipt.model_validate(data)) for name, data in labels.items()}
    out = root / "results"
    out.mkdir(exist_ok=True)
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    setup_error = None
    metadata = None
    try:
        metadata = metadata_fn(model)
        print(f'Ollama {metadata["ollama_version"]} | {metadata["tag"]} | vision available', flush=True)
    except (RuntimeError, ValueError, KeyError) as exc:
        setup_error = str(exc)
        print(setup_error, flush=True)

    predictions, details, runs = [], [], []
    stats = defaultdict(Counter)
    tp = predicted = expected = 0
    for index, (name, label) in enumerate(truth.items(), 1):
        print(f"[{index}/{len(truth)}] {name}", end=" ", flush=True)
        record = (extract(root / "receipts" / name, model) if setup_error is None else
                  {"raw": None, "normalized": None, "error": setup_error, "inference_seconds": None,
                   "validation_issues": [], "ollama_response": None})
        failed = record["error"] is not None
        rows, matches, found, wanted = score(label, None if failed else record["normalized"])
        tp += matches
        predicted += found
        expected += wanted
        for field, correct_value, actual_value, correct in rows:
            stats[field]["correct"] += correct
            stats[field]["count"] += 1
            details.append([name, field, json.dumps(correct_value), json.dumps(actual_value), correct,
                            record["inference_seconds"], record["error"]])
        predictions.append({"receipt": name, **record})
        elapsed = record["inference_seconds"]
        correct_fields = sum(row[-1] for row in rows)
        runs.append({
            "receipt": name, "inference_seconds": elapsed, "error": record["error"],
            "schema_valid": record["normalized"] is not None, "correct_fields": correct_fields,
            "scored_fields": len(rows), "line_item_matches": matches, "predicted_items": found,
            "expected_items": wanted,
        })
        duration = f"{elapsed:.2f}s" if elapsed is not None else "no inference"
        print(f"| {duration} | {record['error'] or f'{correct_fields}/{len(rows)} fields'}", flush=True)

    successful = sum(run["error"] is None for run in runs)
    valid = sum(run["schema_valid"] for run in runs)
    latencies = [run["inference_seconds"] for run in runs if run["inference_seconds"] is not None]
    correct = sum(stat["correct"] for stat in stats.values())
    count = sum(stat["count"] for stat in stats.values())
    summary = {
        "started_at": started, "requested_model": model, "model": metadata,
        "environment": environment(), "configuration": config, "setup_error": setup_error,
        "sample_count": len(runs), "successful_extractions": successful,
        "extraction_failure_rate_percent": percent(len(runs) - successful, len(runs)),
        "json_schema_validity_rate_percent": percent(valid, len(runs)),
        "correct_fields": correct, "scored_fields": count,
        "overall_accuracy_percent": percent(correct, count),
        "field_accuracy": {
            field: {**stat, "accuracy_percent": percent(stat["correct"], stat["count"])}
            for field, stat in stats.items()
        },
        "line_items": {
            "true_positives": tp, "false_positives": predicted - tp, "false_negatives": expected - tp,
            "precision_percent": percent(tp, predicted), "recall_percent": percent(tp, expected),
            "f1_percent": percent(2 * tp, predicted + expected),
        },
        "average_inference_seconds": round(mean(latencies), 6) if latencies else None,
        "receipts": runs,
    }
    for name, data in (("predictions.json", predictions), ("benchmark.json", summary)):
        (out / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    with (out / "benchmark.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["receipt", "field", "expected_json", "actual_json", "correct",
                         "inference_seconds", "extraction_error"])
        writer.writerows(details)
    write_error_analysis(out, predictions, details, summary)
    print(json.dumps({key: summary[key] for key in (
        "sample_count", "successful_extractions", "overall_accuracy_percent",
        "json_schema_validity_rate_percent", "average_inference_seconds", "line_items",
    )}, indent=2))
    return int(not successful)


def write_error_analysis(out, predictions, details, summary):
    lines = [
        "# Benchmark error analysis", "",
        f'Run started {summary["started_at"]}.',
        f'{summary["successful_extractions"]}/{summary["sample_count"]} extractions completed.',
        f'{summary["correct_fields"]}/{summary["scored_fields"]} scored fields matched '
        f'({summary["overall_accuracy_percent"]}%).',
        "The model digest, settings, environment and timings are recorded in benchmark.json.", "",
    ]
    if summary["setup_error"]:
        lines.extend(["The Ollama preflight failed. Model accuracy and latency measurements are pending.", ""])
    mismatches = defaultdict(list)
    for name, field, expected, actual, correct, _, _ in details:
        if not correct:
            mismatches[name].append(f"- `{field}` expected `{expected}` and returned `{actual}`.")
    for record in predictions:
        name = record["receipt"]
        lines.extend([f"## {name}", ""])
        if record["error"]:
            lines.append(f'- Extraction failure. {record["error"]}')
        else:
            lines.extend(mismatches[name] or ["- All scored fields matched."])
        for issue in record["validation_issues"]:
            location = issue["field"] or "response"
            lines.append(f'- Validation at `{location}`. {issue["message"]}.')
        lines.append("")
    (out / "error_analysis.md").write_text("\n".join(lines), encoding="utf-8")
