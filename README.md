# Expense Claims Extraction

A local receipt-to-JSON prototype for the AI/ML internship assessment. It extracts the vendor, date, receipt or invoice number, currency, item names, quantities, unit prices, line amounts, subtotal, tax, discount and total.

## Run on Windows

Install Python 3.10+ and start Ollama with the existing `qwen3.5:2b` model available at `http://localhost:11434`. Run these commands from the project directory.

```powershell
python -m pip install -r requirements.txt
ollama list
python main.py --image receipts/bill1.png
python main.py --benchmark
python -m unittest discover -v
```

Use `--image` with the path to your own PNG or JPEG. Run `python build_samples.py` to regenerate bills 6–10 from their authored labels. Bills 1–5 are the original checked-in images.

## Pipeline

1. The CLI verifies the installed model and its vision capability, then sends the image directly to local Ollama `/api/chat`. The request supplies a Pydantic JSON Schema, uses temperature 0 and seed 42, and disables thinking. The system message treats receipt text as untrusted data.
2. Strict schema validation requires every key and accepts explicit nulls for absent or unreadable data. It rejects malformed JSON, extra keys, numeric strings, booleans in numeric fields and nonfinite numbers. The output retains the exact raw response alongside the normalized object and validation issues.
3. Normalization collapses whitespace, uppercases currency and canonicalizes supported unambiguous dates. Invalid dates are flagged and retained for review. Arithmetic checks use decimal values to flag quantity × unit price, subtotal versus the sum of complete line amounts, and total versus subtotal plus tax less discount. If subtotal is unavailable, the sum of complete lines can serve as the base. For the total check only, unavailable adjustments are assumed zero. These checks preserve extracted amounts.
4. The deterministic evaluator compares predictions against manually authored labels in `ground_truth.json`. The inference request receives the image and common extraction instructions. The ten synthetic receipts cover supermarket and restaurant bills, multiple items, decimal quantities, tax, discounts, blur, rotation, low contrast and missing fields.

## Evaluation methodology

- Text comparisons ignore case and collapse whitespace. Dates compare their normalized calendar values. Supported inputs include ISO, year-first slash dates and English dates with month names. Ambiguous day/month strings are invalid. Quantities compare exactly. Money matches when the absolute difference is at most 0.02 currency units. Two null fields agree on a successfully extracted receipt.
- Line-item matching finds the maximum number of one-to-one pairs that agree on all four item fields, independent of row order. Each pair is one true positive (TP). Unmatched predictions are false positives (FP) and unmatched labels are false negatives (FN). Micro precision = TP / (TP + FP), recall = TP / (TP + FN) and F1 = 2TP / (2TP + FP + FN), pooled over receipts.
- For per-field accuracy, full item pairs are scored first. Remaining rows with the same normalized item name are paired in order. Unmatched expected or predicted rows each contribute four incorrect item fields. Each receipt contributes eight header fields. Per-field accuracy is correct comparisons divided by scored comparisons for that field. Overall accuracy uses the same ratio pooled across all fields. Explicit absence contributes to accuracy, so the aggregate can differ from accuracy on printed fields.
- Failure rate = failed extractions / all receipts. A failed extraction scores zero on every expected field and contributes every expected item as a false negative. Schema validity rate = schema-valid responses / all receipts. Schema validity measures response structure; missing values and arithmetic warnings are tracked separately. Ratios with a zero denominator are reported as null.
- Inference latency is wall-clock time around each attempted Ollama chat request. It includes HTTP overhead and can include model loading. The mean covers all attempted requests, including request errors, and excludes receipts for which no request was attempted.

## Benchmark artifacts

| File | Contents |
| --- | --- |
| [predictions.json](results/predictions.json) | Raw model text, normalized receipt, validation issues and status for each image |
| [benchmark.json](results/benchmark.json) | Model digest, runtime, settings, environment, metrics and per-receipt timings |
| [benchmark.csv](results/benchmark.csv) | Per-receipt field comparisons and timing |
| [error_analysis.md](results/error_analysis.md) | Observed mismatches and validation warnings |

See [the assessment report](REPORT_TEMPLATE.md) for measured results and model sources. A benchmark overwrites the four artifacts. If Ollama is unavailable, preflight failures are logged for every receipt and the command exits with status 1. Such a run represents a setup failure.

## Known limitations

Ten synthetic receipts provide a small demonstration. Accuracy on real scans, handwriting, multilingual layouts and longer receipts remains unmeasured. Arithmetic checks assume line amounts are before receipt-level tax and discounts. Receipts with tax-inclusive pricing, rounding, tips or fees can trigger warnings. Structured output validates shape and types, while omissions, inferred values and prompt-following errors remain possible.
