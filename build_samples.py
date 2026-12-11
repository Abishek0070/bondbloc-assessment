"""Extend the checked-in synthetic dataset while preserving the original five images."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent

# Each row is name, quantity, unit price, line amount, with None for unprinted values.
SAMPLES = [
    ("Harbor Bistro", "2026-12-06", "DEMO-006", "USD",
     [("Pasta", 2, 12.50, 25), ("Soup", 1, 6.50, 6.50), ("Tea", 2, 2.50, 5)],
     36.50, 2.92, 3, 36.42, "clean"),
    ("Orchard Grocery", "2026-12-07", "DEMO-007", "EUR",
     [("Apples kg", 1.5, 2.40, 3.60), ("Yogurt", 3, 1.20, 3.60), ("Pears kg", 0.5, 4, 2)],
     9.20, None, 1.20, 8, "low contrast"),
    ("Maple Bakery", "2026-12-08", "DEMO-008", "CAD",
     [("Bagel", 3, 2, 6), ("Muffin", 2, 3, 6), ("Tea", 1, 2.50, 2.50)],
     14.50, 0.73, None, 15.23, "blur"),
    ("Cedar Supply", "2026-12-09", "DEMO-009", "GBP",
     [("Tape", 2, 4, 8), ("Marker", 4, 1.50, 6), ("Labels", 1, 3, 3)],
     17, 3.40, None, 20.40, "rotate"),
    ("Corner Lunch", None, None, None,
     [("Noodles", None, None, 8.50), ("Lemonade", None, None, 2.50)],
     None, None, None, 11, "missing fields"),
]


def fonts():
    for regular, bold in (
        ("consola.ttf", "consolab.ttf"), ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf"),
    ):
        try:
            return ImageFont.truetype(regular, 24), ImageFont.truetype(bold, 36)
        except OSError:
            continue
    return ImageFont.load_default(size=24), ImageFont.load_default(size=36)


def render(receipt, style, path):
    background, ink = ("#e9e6df", "#8f8a80") if style == "low contrast" else ("#fdfbf3", "#222222")
    image = Image.new("RGB", (740, 595), background)
    draw = ImageDraw.Draw(image)
    regular, bold = fonts()
    draw.text((370, 38), receipt["vendor"], font=bold, fill=ink, anchor="mt")
    lines = []
    if receipt["date"]:
        lines.append(f'Date: {receipt["date"]}')
    if receipt["receipt_number"]:
        lines.append(f'Receipt: {receipt["receipt_number"]}')
    lines.extend(("-" * 45, f'{"Item":<17}{"Qty":>7}{"Unit":>10}{"Amount":>11}', "-" * 45))
    for item in receipt["items"]:
        qty = "" if item["quantity"] is None else f'{item["quantity"]:g}'
        unit = "" if item["unit_price"] is None else f'{item["unit_price"]:.2f}'
        lines.append(f'{item["name"]:<17}{qty:>7}{unit:>10}{item["amount"]:>11.2f}')
    lines.append("-" * 45)
    for key in ("subtotal", "tax", "discount", "total"):
        if receipt[key] is not None:
            currency = receipt["currency"] if key == "total" else None
            label = f"{key.upper()} {currency}" if currency else key.upper()
            lines.append(f'{label:<34}{receipt[key]:>11.2f}')
    lines.append("SYNTHETIC TEST RECEIPT")
    for index, line in enumerate(lines):
        draw.text((44, 103 + index * 33), line, font=regular, fill=ink)
    if style == "blur":
        image = image.filter(ImageFilter.GaussianBlur(1.6))
    if style == "rotate":
        image = image.rotate(13, resample=Image.Resampling.BICUBIC, expand=True, fillcolor="#c8c4ba")
    image.save(path)


def main():
    truth_path = ROOT / "ground_truth.json"
    truth = json.loads(truth_path.read_text(encoding="utf-8"))
    for index in range(1, 6):
        receipt = truth[f"bill{index}.png"]
        receipt.update(receipt_number=f"DEMO-{index:03d}", subtotal=None, tax=None, discount=None)
        for item in receipt["items"]:
            item["unit_price"] = None
    for index, sample in enumerate(SAMPLES, start=6):
        vendor, date, number, currency, items, subtotal, tax, discount, total, style = sample
        receipt = {
            "vendor": vendor, "date": date, "receipt_number": number, "currency": currency,
            "items": [dict(zip(("name", "quantity", "unit_price", "amount"), item)) for item in items],
            "subtotal": subtotal, "tax": tax, "discount": discount, "total": total,
        }
        name = f"bill{index}.png"
        render(receipt, style, ROOT / "receipts" / name)
        truth[name] = receipt
    truth_path.write_text(json.dumps(truth, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
