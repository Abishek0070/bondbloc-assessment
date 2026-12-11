# Benchmark error analysis

Run started 2026-12-12T00:47:45+05:30.
10/10 extractions completed.
168/180 scored fields matched (93.33%).
The model digest, settings, environment and timings are recorded in benchmark.json.

## bill1.png

- `subtotal` expected `null` and returned `100.0`.
- `item.unit_price` expected `null` and returned `30.0`.
- `item.unit_price` expected `null` and returned `40.0`.
- Validation at `tax`. Missing or unreadable.
- Validation at `discount`. Missing or unreadable.

## bill2.png

- All scored fields matched.
- Validation at `subtotal`. Missing or unreadable.
- Validation at `tax`. Missing or unreadable.
- Validation at `discount`. Missing or unreadable.
- Validation at `items.0.unit_price`. Missing or unreadable.
- Validation at `items.1.unit_price`. Missing or unreadable.

## bill3.png

- `subtotal` expected `null` and returned `225.0`.
- Validation at `tax`. Missing or unreadable.
- Validation at `discount`. Missing or unreadable.
- Validation at `items.0.unit_price`. Missing or unreadable.
- Validation at `items.1.unit_price`. Missing or unreadable.
- Validation at `items.2.unit_price`. Missing or unreadable.

## bill4.png

- `subtotal` expected `null` and returned `500.0`.
- `item.unit_price` expected `null` and returned `240.0`.
- `item.unit_price` expected `null` and returned `130.0`.
- Validation at `tax`. Missing or unreadable.
- Validation at `discount`. Missing or unreadable.

## bill5.png

- All scored fields matched.
- Validation at `subtotal`. Missing or unreadable.
- Validation at `tax`. Missing or unreadable.
- Validation at `discount`. Missing or unreadable.
- Validation at `items.0.unit_price`. Missing or unreadable.
- Validation at `items.1.unit_price`. Missing or unreadable.

## bill6.png

- All scored fields matched.

## bill7.png

- All scored fields matched.
- Validation at `tax`. Missing or unreadable.

## bill8.png

- All scored fields matched.
- Validation at `discount`. Missing or unreadable.

## bill9.png

- All scored fields matched.
- Validation at `discount`. Missing or unreadable.

## bill10.png

- `date` expected `null` and returned `"2023-10-15"`.
- `receipt_number` expected `null` and returned `"SYNTHETIC TEST RECEIPT"`.
- `currency` expected `null` and returned `"USD"`.
- `item.quantity` expected `null` and returned `8.5`.
- `item.quantity` expected `null` and returned `2.5`.
- Validation at `subtotal`. Missing or unreadable.
- Validation at `tax`. Missing or unreadable.
- Validation at `discount`. Missing or unreadable.
- Validation at `items.0.unit_price`. Missing or unreadable.
- Validation at `items.1.unit_price`. Missing or unreadable.
