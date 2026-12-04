#!/usr/bin/env python3
"""
Generates every Bronze-layer CSV for the clothing-retail demo: a 60-SKU
catalog, suppliers, customers, 3 stores / 10 sections, and two months
(October -- festive season, November -- regular season) of sales,
purchases and weekly inventory snapshots for each store.

Deterministic (fixed seed) so the repo is reproducible. Run with:

    python scripts/generate_sample_data.py
"""
import csv
import datetime as dt
import os
import random

random.seed(42)

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "data", "bronze")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------------------
# Master data
# ---------------------------------------------------------------------------

STORES = [
    {"store_code": "BLP", "store_name": "Sri Lakshmi Garments - Bellampally", "city": "Bellampally", "store_type": "standalone"},
    {"store_code": "ICH", "store_name": "Sri Lakshmi Textiles - Ichoda", "city": "Ichoda", "store_type": "multi_floor"},
    {"store_code": "MCL", "store_name": "Sri Lakshmi Fashions - Mancherial", "city": "Mancherial", "store_type": "standalone"},
]

SECTIONS = [
    {"section_code": "BLP-GF-MEN", "store_code": "BLP", "floor": "ground", "department": "men", "section_name": "Menswear"},
    {"section_code": "BLP-GF-WOMEN", "store_code": "BLP", "floor": "ground", "department": "women", "section_name": "Womenswear"},
    {"section_code": "BLP-GF-KIDS", "store_code": "BLP", "floor": "ground", "department": "kids", "section_name": "Kidswear"},
    {"section_code": "MCL-GF-MEN", "store_code": "MCL", "floor": "ground", "department": "men", "section_name": "Menswear"},
    {"section_code": "MCL-GF-WOMEN", "store_code": "MCL", "floor": "ground", "department": "women", "section_name": "Womenswear"},
    {"section_code": "MCL-GF-KIDS", "store_code": "MCL", "floor": "ground", "department": "kids", "section_name": "Kidswear"},
    {"section_code": "ICH-GF-MEN", "store_code": "ICH", "floor": "ground", "department": "men", "section_name": "Menswear"},
    {"section_code": "ICH-GF-WOMEN", "store_code": "ICH", "floor": "ground", "department": "women", "section_name": "Womenswear Daily Wear"},
    {"section_code": "ICH-FF-KIDS", "store_code": "ICH", "floor": "first", "department": "kids", "section_name": "Kidswear"},
    {"section_code": "ICH-FF-FESTIVE", "store_code": "ICH", "floor": "first", "department": "women", "section_name": "Festive & Ethnic Wear"},
]

SUPPLIERS = [
    {"supplier_code": "SUP01", "supplier_name": "Hyderabad Textile Traders", "city": "Hyderabad"},
    {"supplier_code": "SUP02", "supplier_name": "Surat Fabrics Wholesale", "city": "Surat"},
    {"supplier_code": "SUP03", "supplier_name": "Tirupur Knitwear Exports", "city": "Tirupur"},
    {"supplier_code": "SUP04", "supplier_name": "Karimnagar Garment Agency", "city": "Karimnagar"},
    {"supplier_code": "SUP05", "supplier_name": "Mumbai Festive Collections", "city": "Mumbai"},
]

CUSTOMERS = [
    {"customer_code": "WALKIN", "customer_name": "Walk-in Retail Customer", "customer_type": "retail_walkin", "city": "various"},
    {"customer_code": "WC01", "customer_name": "Venkatesh Readymades (Asifabad)", "customer_type": "wholesale", "city": "Asifabad"},
    {"customer_code": "WC02", "customer_name": "New Bharat Garments (Mandamarri)", "customer_type": "wholesale", "city": "Mandamarri"},
    {"customer_code": "WC03", "customer_name": "Siri Boutique (Luxettipet)", "customer_type": "wholesale", "city": "Luxettipet"},
    {"customer_code": "WC04", "customer_name": "Durga Tailors Supply (Jaipur Nagaram)", "customer_type": "wholesale", "city": "Jaipur Nagaram"},
    {"customer_code": "WC05", "customer_name": "Sai Kids Corner (Chennur)", "customer_type": "wholesale", "city": "Chennur"},
]

BRANDS = ["Trendz", "Classico", "UrbanThread", "CottonComfort", "FestiveWeave", "MilanoKids", "RegalCotton", "SouthernLoom"]

CATALOG = {
    "men": {
        "subcats": ["Shirt", "T-Shirt", "Trouser", "Jeans", "Kurta", "Blazer"],
        "sizes": ["S", "M", "L", "XL", "XXL"],
        "price_range": (399, 2499),
    },
    "women": {
        "subcats": ["Saree", "Kurti", "Salwar Suit", "Leggings", "Top", "Blouse"],
        "sizes": ["Free Size", "S", "M", "L", "XL"],
        "price_range": (349, 3499),
    },
    "kids": {
        "subcats": ["Frock", "Shirt", "Shorts", "T-Shirt", "Ethnic Set"],
        "sizes": ["2-4Y", "4-6Y", "6-8Y", "8-10Y", "10-12Y"],
        "price_range": (249, 1499),
    },
}
COLORS = ["Red", "Blue", "Green", "Black", "White", "Maroon", "Mustard", "Pink", "Navy", "Beige"]
SEASONS = ["summer", "winter", "festive", "all_season"]


def build_products():
    products = []
    pid = 1
    for category, meta in CATALOG.items():
        for _ in range(20):
            subcat = random.choice(meta["subcats"])
            cost = random.randint(*meta["price_range"])
            mrp = round(cost * random.uniform(1.6, 2.2), -1)
            selling = round(mrp * random.uniform(0.82, 0.95), -1)
            products.append({
                "product_code": f"{category[:1].upper()}{pid:04d}",
                "category": category,
                "subcategory": subcat,
                "brand": random.choice(BRANDS),
                "size": random.choice(meta["sizes"]),
                "color": random.choice(COLORS),
                "gender_segment": category,
                "season": random.choice(SEASONS),
                "cost_price": cost,
                "mrp": mrp,
                "selling_price": selling,
            })
            pid += 1
    return products


PRODUCTS = build_products()
PRODUCTS_BY_CAT = {
    cat: [p for p in PRODUCTS if p["category"] == cat] for cat in CATALOG
}
SECTIONS_BY_STORE_DEPT = {}
for s in SECTIONS:
    SECTIONS_BY_STORE_DEPT.setdefault((s["store_code"], s["department"]), []).append(s["section_code"])
# Ichoda's festive section additionally sells women's items alongside the main women's section
SECTIONS_BY_STORE_DEPT[("ICH", "women")].append("ICH-FF-FESTIVE")


def write_csv(path, rows, columns):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_master_batch(folder, products):
    os.makedirs(folder, exist_ok=True)
    write_csv(os.path.join(folder, "stores.csv"), STORES, ["store_code", "store_name", "city", "store_type"])
    write_csv(os.path.join(folder, "sections.csv"), SECTIONS, ["section_code", "store_code", "floor", "department", "section_name"])
    write_csv(os.path.join(folder, "suppliers.csv"), SUPPLIERS, ["supplier_code", "supplier_name", "city"])
    write_csv(os.path.join(folder, "customers.csv"), CUSTOMERS, ["customer_code", "customer_name", "customer_type", "city"])
    write_csv(
        os.path.join(folder, "products.csv"), products,
        ["product_code", "category", "subcategory", "brand", "size", "color",
         "gender_segment", "season", "cost_price", "mrp", "selling_price"],
    )


# ---------------------------------------------------------------------------
# Monthly transactional data per store
# ---------------------------------------------------------------------------

STORE_SCALE = {"BLP": (8, 16), "ICH": (18, 32), "MCL": (7, 14)}
WHOLESALE_CUSTOMERS = [c["customer_code"] for c in CUSTOMERS if c["customer_type"] == "wholesale"]


def daterange(start, end):
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def pick_product_for_section(store_code, section_code):
    dept = next(s["department"] for s in SECTIONS if s["section_code"] == section_code)
    return random.choice(PRODUCTS_BY_CAT[dept])


def generate_store_month(store_code, products_by_code, month_label, start, end,
                          festive_boost_until=None, invoice_seq_start=1, po_seq_start=1):
    sales_rows, purchase_rows, inventory_rows = [], [], []
    invoice_seq = invoice_seq_start
    po_seq = po_seq_start
    lo, hi = STORE_SCALE[store_code]
    sections_here = [s["section_code"] for s in SECTIONS if s["store_code"] == store_code]

    for day in daterange(start, end):
        boost = 1.55 if (festive_boost_until and day <= festive_boost_until) else 1.0
        n_txns = int(random.randint(lo, hi) * boost)

        for _ in range(n_txns):
            is_wholesale = random.random() < 0.08
            customer_code = random.choice(WHOLESALE_CUSTOMERS) if is_wholesale else "WALKIN"
            channel = "wholesale" if is_wholesale else "retail"
            payment_mode = random.choice(["cash", "upi", "card"]) if channel == "retail" else random.choice(["credit", "upi"])
            invoice_no = f"{store_code}-{month_label}-{invoice_seq:05d}"
            invoice_seq += 1
            # Each line in an invoice uses a distinct section (a POS line
            # item is unique per product; buying more of the same product
            # increases its qty rather than adding a duplicate line), so
            # sampling sections without replacement guarantees distinct
            # (product, section) pairs within one invoice.
            n_lines = min(random.randint(2, 6), len(sections_here)) if is_wholesale else min(random.randint(1, 3), len(sections_here))
            used_sections = random.sample(sections_here, k=n_lines)
            for section_code in used_sections:
                product = pick_product_for_section(store_code, section_code)
                qty = random.randint(3, 15) if is_wholesale else random.randint(1, 3)
                unit_price = product["selling_price"] if not is_wholesale else round(product["selling_price"] * 0.82, -1)
                discount_pct = random.choice([0, 0, 0, 5, 10]) if not is_wholesale else random.choice([5, 10, 15])
                line_amount = round(unit_price * qty * (1 - discount_pct / 100), 2)
                sales_rows.append({
                    "invoice_no": invoice_no, "store_code": store_code, "sale_date": day.isoformat(),
                    "channel": channel, "payment_mode": payment_mode, "customer_code": customer_code,
                    "product_code": product["product_code"], "section_code": section_code,
                    "qty": qty, "unit_price": unit_price, "discount_pct": discount_pct, "line_amount": line_amount,
                })

        # Stock replenishment: a handful of purchase lines roughly weekly
        if day.weekday() == 0:  # Monday restock
            for _ in range(random.randint(3, 6)):
                section_code = random.choice(sections_here)
                product = pick_product_for_section(store_code, section_code)
                supplier_code = random.choice([s["supplier_code"] for s in SUPPLIERS])
                qty = random.randint(10, 40)
                po_no = f"{store_code}-PO-{month_label}-{po_seq:05d}"
                po_seq += 1
                purchase_rows.append({
                    "po_no": po_no, "store_code": store_code, "purchase_date": day.isoformat(),
                    "supplier_code": supplier_code, "product_code": product["product_code"],
                    "section_code": section_code, "qty": qty, "cost_price": product["cost_price"],
                })

    # Weekly inventory snapshot per product+section actually sold or stocked this month
    seen_pairs = sorted({(r["product_code"], r["section_code"]) for r in sales_rows} |
                         {(r["product_code"], r["section_code"]) for r in purchase_rows})
    snapshot_days = [d for d in daterange(start, end) if d.weekday() == 5]  # Saturdays
    running_stock = {pair: random.randint(20, 60) for pair in seen_pairs}
    for day in snapshot_days:
        for pair in seen_pairs:
            product_code, section_code = pair
            sold_this_week = sum(
                r["qty"] for r in sales_rows
                if r["product_code"] == product_code and r["section_code"] == section_code
                and day - dt.timedelta(days=6) <= dt.date.fromisoformat(r["sale_date"]) <= day
            )
            restocked_this_week = sum(
                r["qty"] for r in purchase_rows
                if r["product_code"] == product_code and r["section_code"] == section_code
                and day - dt.timedelta(days=6) <= dt.date.fromisoformat(r["purchase_date"]) <= day
            )
            running_stock[pair] = max(0, running_stock[pair] - sold_this_week + restocked_this_week)
            inventory_rows.append({
                "as_of_date": day.isoformat(), "store_code": store_code,
                "product_code": product_code, "section_code": section_code,
                "qty_on_hand": running_stock[pair], "reorder_level": 15,
            })

    return sales_rows, purchase_rows, inventory_rows, invoice_seq, po_seq


def main():
    products = PRODUCTS
    write_master_batch(os.path.join(OUT, "master_batch1"), products)

    # a November price revision for ~15 products (demonstrates product_price_sat history)
    revised = [dict(p) for p in products]
    revise_targets = random.sample(revised, 15)
    for p in revise_targets:
        p["selling_price"] = round(p["selling_price"] * random.uniform(1.05, 1.15), -1)
        p["mrp"] = round(max(p["mrp"], p["selling_price"] * 1.1), -1)
    write_master_batch(os.path.join(OUT, "master_batch2"), revised)

    products_by_code = {p["product_code"]: p for p in products}

    for store in STORES:
        code = store["store_code"]
        oct_sales, oct_purch, oct_inv, next_inv_seq, next_po_seq = generate_store_month(
            code, products_by_code, "OCT",
            dt.date(2026, 10, 1), dt.date(2026, 10, 31),
            festive_boost_until=dt.date(2026, 10, 15),
        )
        nov_sales, nov_purch, nov_inv, _, _ = generate_store_month(
            code, products_by_code, "NOV",
            dt.date(2026, 11, 1), dt.date(2026, 11, 30),
            festive_boost_until=None,
            invoice_seq_start=next_inv_seq, po_seq_start=next_po_seq,
        )

        folder = os.path.join(OUT, code.lower())
        os.makedirs(folder, exist_ok=True)
        write_csv(os.path.join(folder, "sales_oct.csv"), oct_sales,
                  ["invoice_no", "store_code", "sale_date", "channel", "payment_mode", "customer_code",
                   "product_code", "section_code", "qty", "unit_price", "discount_pct", "line_amount"])
        write_csv(os.path.join(folder, "purchases_oct.csv"), oct_purch,
                  ["po_no", "store_code", "purchase_date", "supplier_code", "product_code",
                   "section_code", "qty", "cost_price"])
        write_csv(os.path.join(folder, "inventory_oct.csv"), oct_inv,
                  ["as_of_date", "store_code", "product_code", "section_code", "qty_on_hand", "reorder_level"])

        write_csv(os.path.join(folder, "sales_nov.csv"), nov_sales,
                  ["invoice_no", "store_code", "sale_date", "channel", "payment_mode", "customer_code",
                   "product_code", "section_code", "qty", "unit_price", "discount_pct", "line_amount"])
        write_csv(os.path.join(folder, "purchases_nov.csv"), nov_purch,
                  ["po_no", "store_code", "purchase_date", "supplier_code", "product_code",
                   "section_code", "qty", "cost_price"])
        write_csv(os.path.join(folder, "inventory_nov.csv"), nov_inv,
                  ["as_of_date", "store_code", "product_code", "section_code", "qty_on_hand", "reorder_level"])

        print(f"{code}: Oct {len(oct_sales)} sale lines / {len(oct_purch)} purchase lines / {len(oct_inv)} inventory rows; "
              f"Nov {len(nov_sales)} sale lines / {len(nov_purch)} purchase lines / {len(nov_inv)} inventory rows")

    print("Bronze data written to", OUT)


if __name__ == "__main__":
    main()
