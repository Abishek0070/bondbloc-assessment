# Expense Claims Extraction | AI/ML internship assessment

## 1. Use case and justification

Expense claims require reviewers to transcribe vendors, dates, identifiers, item details and totals from receipt images. A small local vision-language model can turn those images into structured JSON that reviewers can compare with the originals. The pipeline preserves raw model text and flags discrepancies for review. The assessment uses only ten synthetic receipts.

## 2. Model selection

| Model and version | Licence | Modality | Receipt suitability and decision |
| --- | --- | --- | --- |
| Qwen3.5-2B, Ollama tag `qwen3.5:2b` | Apache 2.0 | Image and text to text | Selected for direct image-to-JSON extraction using the already installed model. [Official model card](https://huggingface.co/Qwen/Qwen3.5-2B), [Ollama tag](https://ollama.com/library/qwen3.5:2b) |
| Qwen3-VL-2B-Instruct | Apache 2.0 | Image and text to text | A similarly sized direct extraction candidate for documents and tables. Researched only because this assessment uses the installed Qwen3.5 model. [Official model card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) |
| PaddleOCR PP-OCRv5 mobile detection and recognition | Apache 2.0 for both weights | Image to text with text regions | Suits OCR-first extraction where text positions help reconstruct rows. Would require parsing or a separate field extraction stage. Researched only. [Official detection model](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det), [official recognition model](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec) |

## 3. Measured accuracy and limitations

The December 12, 2026 benchmark ran all ten receipts on Windows with Python 3.11.15, Ollama 0.40.21 and an NVIDIA RTX 3050 Laptop GPU with 6 GB VRAM. Ollama reported the installed Qwen3.5-2B artifact as GGUF Q8_0 with digest `0689d44085e06d165161a8a9a1731344278cfb5aade63a3c3dbdb48ab54b130a`. The run used temperature 0, seed 42, a 4,096-token context, a 1,024-token output limit and thinking disabled. Qwen3.5-2B was the sole model benchmarked.

| Metric | Measured result |
| --- | ---: |
| Overall field accuracy | 93.33% (168/180) |
| Vendor and total accuracy | 100% each (10/10) |
| Date, receipt number and currency accuracy | 90% each (9/10) |
| Subtotal accuracy | 70% (7/10) |
| Tax and discount accuracy | 100% each (10/10) |
| Item name and line amount accuracy | 100% each (25/25) |
| Item quantity accuracy | 92% (23/25) |
| Item unit price accuracy | 84% (21/25) |
| Line-item precision, recall and F1 | 76.00% each (19 full matches, 6 false positives, 6 false negatives) |
| JSON schema validity | 100% (10/10) |
| Extraction failure rate | 0% (0/10) |
| Average inference latency | 7.21 seconds per receipt (6.50–7.79 seconds) |

All 12 field errors occurred where the label was null. The model inferred unit prices on bills 1 and 4 and copied the total into the unprinted subtotal on bills 1, 3 and 4. On bill 10 it supplied a date, receipt number and currency and treated two line amounts as quantities. Each response still passed schema validation. Arithmetic checks can flag inconsistent values, while a mathematically consistent inference can still be absent from the image.

Per-receipt timing and configuration are in [benchmark.json](results/benchmark.json). See [error_analysis.md](results/error_analysis.md) for the observed failures and [the README](README.md#evaluation-methodology) for scoring formulas. The small synthetic dataset and single hardware configuration limit generalization. Accuracy on real receipts, longer layouts and unfamiliar scripts remains unmeasured.

