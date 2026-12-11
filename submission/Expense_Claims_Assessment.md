# Expense Claims Automation

AI & Machine Learning Internship · Take-home assessment

## 1. Use Case 1 – Expense Claims

Someone processing an expense claim usually has to read the receipt and type its date, vendor, items and total into another system. I chose this use case because a receipt is a small, self-contained document and I can check each extracted value against what is printed. The difficult part is keeping line items together and leaving a field blank when the receipt does not show it.

I built a Python CLI that sends the image to a local vision model through Ollama. The model returns JSON with fields for the vendor, date, receipt number, currency, line items, subtotal, tax, discount and total. Pydantic checks the structure. The code then normalizes dates and text, checks the arithmetic where enough values are available, and returns the fields and any warnings for review. It also keeps the original model response.

<!-- flow -->
```text
Receipt image → Python CLI → Ollama / Qwen3.5 → JSON schema check → Fields and warnings
```
<!-- /flow -->

## 2. Model Choice

| Model | Decision | Licence and official source |
| --- | --- | --- |
| Qwen3.5-2B, Ollama `qwen3.5:2b`, GGUF Q8_0 | **Tested.** Already installed, accepts images directly and fit the available 6 GB GPU. | Apache 2.0 · [Model card](https://huggingface.co/Qwen/Qwen3.5-2B) · [Ollama tag](https://ollama.com/library/qwen3.5:2b) |
| Qwen3-VL-2B-Instruct | **Researched.** Another compact vision-language model that could extract fields directly from images. | Apache 2.0 · [Model card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) |
| PaddleOCR PP-OCRv5 mobile detection and recognition | **Researched.** Can locate and read text. A separate parser would have to group the text into receipt fields and line items. | Apache 2.0 for both weights · [PP-OCRv5_mobile_det](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det) · [PP-OCRv5_mobile_rec](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec) |

Running Qwen3.5 locally keeps images on the machine and avoids per-request API fees. The trade-off is that latency depends on the machine and larger images can exhaust the configured context. The small model can also return plausible values for missing fields.

<!-- page -->

## 3. Accuracy and Evaluation

### Synthetic benchmark

I used ten synthetic receipts covering restaurant, grocery and retail layouts, with blur, rotation, low contrast and missing fields. The labels came from the printed receipts or the values used to generate them. The model received the image and extraction instructions. The evaluation code compared its output with the labels separately.

Field accuracy is correct values divided by scored values. The evaluator normalizes dates, ignores case and extra whitespace, and allows a difference of 0.02 for monetary values. Quantity is compared exactly. Correct nulls count, and failed extractions count as wrong. A full line-item match requires the name, quantity, unit price and amount to agree, with each row used once.

| Metric | Result on 10 receipts |
| --- | ---: |
| Overall field accuracy | 93.33% (168/180) |
| Line-item precision, recall and F1 | 76% each (19 full matches, 6 extra and 6 missed) |
| Schema validity and extraction failure rate | 100% valid, 0% failed |
| Mean inference time | 7.21 s |

### Field accuracy

<!-- chart -->
| Field | Correct / scored | Accuracy |
| --- | ---: | ---: |
| Vendor | 10/10 | 100% |
| Date | 9/10 | 90% |
| Receipt number | 9/10 | 90% |
| Currency | 9/10 | 90% |
| Subtotal | 7/10 | 70% |
| Tax | 10/10 | 100% |
| Discount | 10/10 | 100% |
| Total | 10/10 | 100% |
| Item name | 25/25 | 100% |
| Item quantity | 23/25 | 92% |
| Item unit price | 21/25 | 84% |
| Line amount | 25/25 | 100% |
<!-- /chart -->

The benchmark used Ollama 0.40.21 on Windows with an RTX 3050 Laptop GPU, temperature 0 and a 4,096-token context. All 12 field errors involved unprinted values. For example, the model copied totals into the subtotal field and inferred some unit prices. A valid JSON response can still contain those errors.

<!-- page -->

### Additional images from `test-subs`

I ran all five files through the same model and settings. I converted AVIF and WebP files to PNG before sending them. The Shop Name AVIF and WebP files show the same layout, so I counted one in the accuracy check. I read the vendor and printed total before reviewing predictions and used the same matching rules as above for those two fields.

| File | Vendor returned | Printed total | Extracted total | Time |
| --- | --- | ---: | ---: | ---: |
| Watermarked template | Context limit | 32.20 | - | 8.17 s |
| Photographed invoice | `"null"` | 12.00 | 12.00 | 5.89 s |
| Shop Name (AVIF) | SHOP NAME | 16.50 | 16.50 | 9.40 s |
| Shop Name (WebP) | SHOP NAME | 16.50 | 16.50 | 9.33 s |
| Gourmet Coffee | GOURMET COFFEE | 44.61 | 44.61 | 8.94 s |

On the first pass, 4/5 responses passed the schema check (mean request time 8.35 s, including the failed request). Across four distinct images, totals matched on 3/4 and vendors on 2/4. The photographed invoice had no printed vendor and returned the string `"null"` instead of JSON `null`.

Ollama rejected the 2048 × 2048 watermarked image because the request exceeded the 4,096-token context. A separate 1024 × 1024 retry recovered the total of 32.20 in 11.14 s. I kept the original failure in the first-pass scores.

<!-- example -->
[Shop Name source image, Freepik template](../test-subs/realistic-receipt-template_23-2147938550.webp)

```json
{
  "vendor": "SHOP NAME",
  "date": "2023-12-25",
  "currency": "USD",
  "subtotal": 16.5,
  "tax": 20.0,
  "discount": 3.5,
  "total": 16.5
}
```
<!-- /example -->

Shop Name example (Freepik template). The total matched, but the model supplied a date and currency that were absent and read the cash and change amounts as tax and discount.

## 4. Conclusion

The tool can draft receipt entries locally. The extra images show why I would keep a review step for missing fields and processing failures. With more time, I would test a broader set of receipts, resize large inputs before inference, and measure how often the model adds fields that were never printed.

[Full test-subs results](../results/test_subs_results.json) · [Synthetic benchmark](../results/benchmark.json)

## Appendix · Test-subs images and outputs

### A1. Watermarked template

`istockphoto-1353555259-2048x2048.jpg`

First pass 8.17 s · Input JPG · Ground truth vendor null, total 32.20

First pass failed. Ollama reported Ollama /api/chat HTTP 400: {"error":"request (4327 tokens) exceeds the available context size (4096 tokens), try increasing it"}

![Watermarked template original image](../test-subs/istockphoto-1353555259-2048x2048.jpg)

1024 × 1024 PNG retry · 11.14 s · Total matched. Vendor did not match.

**Normalized output after resize retry**

```json
{
  "vendor": "null",
  "date": "2024-06-10",
  "receipt_number": "01234, Lorem ipsum, Dolor, 10/6",
  "currency": "USD",
  "items": [
    {"name": "Lorem ipsum", "quantity": 1.0,
     "unit_price": 2.5, "amount": 2.5},
    {"name": "Dolor sir amet", "quantity": 2.0,
     "unit_price": 6.25, "amount": 12.5},
    {"name": "Consectetur", "quantity": 2.0,
     "unit_price": 3.5, "amount": 7.0},
    {"name": "Adipiscing", "quantity": 1.0,
     "unit_price": 4.7, "amount": 4.7},
    {"name": "Eiusmod tempor", "quantity": 3.0,
     "unit_price": 8.1, "amount": 24.3},
    {"name": "Incididunt", "quantity": 1.0,
     "unit_price": 7.15, "amount": 7.15}
  ],
  "subtotal": 32.2,
  "tax": null,
  "discount": null,
  "total": 32.2
}
```

**Validation warnings**

- tax - Missing or unreadable
- discount - Missing or unreadable
- subtotal - Sum of line amounts gives 58.15, extracted 32.2

### A2. Photographed invoice

`istockphoto-1920948845-612x612.jpg`

First pass 5.89 s · Input JPG · Ground truth vendor null, total 12.00

First-pass check: vendor did not match, total matched.

![Photographed invoice original image](../test-subs/istockphoto-1920948845-612x612.jpg)

**Normalized output**

```json
{
  "vendor": "null",
  "date": "2024-05-31",
  "receipt_number": "1047",
  "currency": "RM",
  "items": [
    {"name": "MATCHA GELATO SINGLE", "quantity": 1.0,
     "unit_price": 15.0, "amount": 15.0}
  ],
  "subtotal": 12.0,
  "tax": 0.0,
  "discount": -3.0,
  "total": 12.0
}
```

**Validation warnings**

- currency - Expected a three-letter currency code
- subtotal - Sum of line amounts gives 15.0, extracted 12.0
- total - Subtotal + tax - discount (unavailable adjustments assumed zero for this check) gives 15.0, extracted 12.0

### A3. Shop Name (AVIF)

`realistic-receipt-template_23-2147938550.avif`

First pass 9.40 s · Input PNG · Ground truth vendor "SHOP NAME", total 16.50

First-pass check: vendor matched, total matched.

![Shop Name (AVIF) original image](../test-subs/realistic-receipt-template_23-2147938550.avif)

**Normalized output**

```json
{
  "vendor": "SHOP NAME",
  "date": "2023-12-25",
  "receipt_number": "null",
  "currency": "USD",
  "items": [
    {"name": "Lorem", "quantity": 1.0,
     "unit_price": 1.1, "amount": 1.1},
    {"name": "Ipsum", "quantity": 1.0,
     "unit_price": 2.2, "amount": 2.2},
    {"name": "Dolor sit amet", "quantity": 1.0,
     "unit_price": 3.3, "amount": 3.3},
    {"name": "Consectetur", "quantity": 1.0,
     "unit_price": 4.4, "amount": 4.4},
    {"name": "Adipiscing elit", "quantity": 1.0,
     "unit_price": 5.5, "amount": 5.5}
  ],
  "subtotal": 16.5,
  "tax": 20.0,
  "discount": 3.5,
  "total": 16.5
}
```

**Validation warnings**

- total - Subtotal + tax - discount (unavailable adjustments assumed zero for this check) gives 33.0, extracted 16.5

### A4. Shop Name (WebP)

`realistic-receipt-template_23-2147938550.webp`

First pass 9.33 s · Input PNG · Ground truth vendor "SHOP NAME", total 16.50

First-pass check: vendor matched, total matched. This WebP duplicates the AVIF layout and is excluded from the distinct-image scores.

![Shop Name (WebP) original image](../test-subs/realistic-receipt-template_23-2147938550.webp)

**Normalized output**

```json
{
  "vendor": "SHOP NAME",
  "date": "2023-12-25",
  "receipt_number": "CASH RECEIPT",
  "currency": "USD",
  "items": [
    {"name": "Lorem", "quantity": 1.0,
     "unit_price": 1.1, "amount": 1.1},
    {"name": "Ipsum", "quantity": 1.0,
     "unit_price": 2.2, "amount": 2.2},
    {"name": "Dolor sit amet", "quantity": 1.0,
     "unit_price": 3.3, "amount": 3.3},
    {"name": "Consectetur", "quantity": 1.0,
     "unit_price": 4.4, "amount": 4.4},
    {"name": "Adipiscing elit", "quantity": 1.0,
     "unit_price": 5.5, "amount": 5.5}
  ],
  "subtotal": 16.5,
  "tax": 0.0,
  "discount": 0.0,
  "total": 16.5
}
```

**Validation warnings**

No validation warnings.

### A5. Gourmet Coffee

`receipt-template-collection-with-realistic-design_23-2147928170.avif`

First pass 8.94 s · Input PNG · Ground truth vendor "GOURMET COFFEE", total 44.61

First-pass check: vendor matched, total matched.

![Gourmet Coffee original image](../test-subs/receipt-template-collection-with-realistic-design_23-2147928170.avif)

**Normalized output**

```json
{
  "vendor": "GOURMET COFFEE",
  "date": "2019-04-04",
  "receipt_number": "11346093268",
  "currency": "USD",
  "items": [
    {"name": "CAPUCCINO", "quantity": 1.0,
     "unit_price": 5.4, "amount": 5.4},
    {"name": "CHOCOLATE DONUT", "quantity": 1.0,
     "unit_price": 8.13, "amount": 8.13},
    {"name": "CAESAR SALAD", "quantity": 2.0,
     "unit_price": 23.38, "amount": 46.76},
    {"name": "ICED TEA", "quantity": 1.0,
     "unit_price": 4.6, "amount": 4.6}
  ],
  "subtotal": 41.51,
  "tax": 3.1,
  "discount": null,
  "total": 44.61
}
```

**Validation warnings**

- discount - Missing or unreadable
- subtotal - Sum of line amounts gives 64.89, extracted 41.51
