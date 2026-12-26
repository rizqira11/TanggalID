import csv
import json
import math
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import dateparser
from dateparser.search import search_dates
from normalizer_id import normalize_id_temporal

BASE = datetime(2026, 12, 25, 10, 0)
ROOT = Path(__file__).parent


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return (max(0.0, center - half) * 100, min(1.0, center + half) * 100)


def mcnemar_exact_p(b, c):
    """Exact two-sided McNemar binomial p-value for discordant pairs (b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # sum_{i=0..k} C(n, i) * 0.5^n * 2
    prob = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * prob)


def fmt_dt(dt, gran):
    if dt is None:
        return None
    if gran == "datetime":
        return dt.strftime("%Y-%m-%d %H:%M")
    return dt.strftime("%Y-%m-%d")


def run_chrono_batch(items):
    proc = subprocess.run(
        ["node", str(ROOT / "js_eval" / "eval_chrono_batch.js")],
        input=json.dumps(items, ensure_ascii=False),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def eval_dateparser_phrase(text, gran):
    r = dateparser.parse(text, languages=["id"], settings={"RELATIVE_BASE": BASE})
    return fmt_dt(r, gran)


def eval_dateparser_sentence(text, gran):
    res = search_dates(text, languages=["id"], settings={"RELATIVE_BASE": BASE})
    if not res:
        return None
    # Ambil kecocokan pertama
    return fmt_dt(res[0][1], "date" if gran == "none" else gran)


def score_row(pred, expected, gran):
    if gran == "none":
        return "TN" if pred is None else "FP"
    if pred is None:
        return "KOSONG"
    return "OK" if pred == expected else "SALAH"


def evaluate_dataset(csv_name, is_sentence=False):
    with (ROOT / csv_name).open(encoding="utf-8") as f:
        cases = list(csv.DictReader(f))

    raw_items = [{"text": c["text"], "granularity": c["granularity"]} for c in cases]
    norm_texts = [normalize_id_temporal(c["text"]) for c in cases]
    norm_items = [{"text": t, "granularity": c["granularity"]} for t, c in zip(norm_texts, cases)]

    ch_raw = run_chrono_batch(raw_items)
    ch_norm = run_chrono_batch(norm_items)

    dp_fn = eval_dateparser_sentence if is_sentence else eval_dateparser_phrase

    results = []
    for idx, c in enumerate(cases):
        nt = norm_texts[idx]
        preds = {
            "dateparser_raw": dp_fn(c["text"], c["granularity"]),
            "dateparser_norm": dp_fn(nt, c["granularity"]),
            "chrono_raw": ch_raw[idx]["pred"],
            "chrono_norm": ch_norm[idx]["pred"],
        }
        row = {
            "id": c["id"],
            "category": c["category"],
            "granularity": c["granularity"],
            "text": c["text"],
            "normalized": nt,
            "expected": c["expected"],
        }
        for k, p in preds.items():
            row[f"{k}_pred"] = p or ""
            row[f"{k}_status"] = score_row(p, c["expected"], c["granularity"])
        results.append(row)
    return results


def summarize(name, rows, has_negatives=False):
    print(f"\n==================== {name} ====================")
    pos_rows = [r for r in rows if r["granularity"] != "none"]
    neg_rows = [r for r in rows if r["granularity"] == "none"]
    n_pos = len(pos_rows)
    n_neg = len(neg_rows)

    models = ["dateparser_raw", "dateparser_norm", "chrono_raw", "chrono_norm"]
    print(f"Positif (N={n_pos}):")
    print(f"{'Sistem':<18} {'OK':>4} {'%OK':>6} {'CI95':>13} {'SALAH':>6} {'%SALAH':>7} {'KOSONG':>7}")
    for m in models:
        ok = sum(1 for r in pos_rows if r[f"{m}_status"] == "OK")
        sal = sum(1 for r in pos_rows if r[f"{m}_status"] == "SALAH")
        kos = sum(1 for r in pos_rows if r[f"{m}_status"] == "KOSONG")
        lo, hi = wilson(ok, n_pos)
        print(f"{m:<18} {ok:>4} {ok/n_pos*100:>5.1f}% [{lo:4.1f}-{hi:4.1f}%] {sal:>6} {sal/n_pos*100:>6.1f}% {kos:>7}")

    # McNemar tests
    print("\nUji McNemar (Positif):")
    for base_m, norm_m in [("dateparser_raw", "dateparser_norm"), ("chrono_raw", "chrono_norm")]:
        b = sum(1 for r in pos_rows if r[f"{base_m}_status"] != "OK" and r[f"{norm_m}_status"] == "OK")
        c = sum(1 for r in pos_rows if r[f"{base_m}_status"] == "OK" and r[f"{norm_m}_status"] != "OK")
        p = mcnemar_exact_p(b, c)
        print(f"  {base_m} -> {norm_m}: naik={b}, turun={c}, net=+{b-c}, exact p={p:.3e}")

    # Per-category breakdown
    cats = []
    for r in pos_rows:
        if r["category"] not in cats:
            cats.append(r["category"])
    print("\nAkurasi per kategori:")
    for cat in cats:
        sub = [r for r in pos_rows if r["category"] == cat]
        n = len(sub)
        parts = []
        for m in models:
            ok = sum(1 for r in sub if r[f"{m}_status"] == "OK")
            sal = sum(1 for r in sub if r[f"{m}_status"] == "SALAH")
            parts.append(f"{m}={ok}/{n}(sal:{sal})")
        print(f"  {cat:<25}: " + " | ".join(parts))

    if has_negatives and n_neg:
        print(f"\nKontrol Negatif (N={n_neg}, tanpa tanggal/waktu):")
        for m in models:
            fp = sum(1 for r in neg_rows if r[f"{m}_status"] == "FP")
            print(f"  {m:<18}: FP={fp}/{n_neg} ({fp/n_neg*100:.1f}%)")

    # Show remaining failures for chrono_norm and dateparser_norm
    for m in ["chrono_norm", "dateparser_norm"]:
        fails = [r for r in pos_rows if r[f"{m}_status"] != "OK"]
        print(f"\nSisa kegagalan {m} ({len(fails)} kasus):")
        for r in fails[:15]:
            print(f"  [{r['id']} {r[f'{m}_status']}] {r['text']!r} => norm: {r['normalized']!r} | harap {r['expected']} | dapat {r[f'{m}_pred']!r}")


r_phrase = evaluate_dataset("dataset_tanggalid.csv", is_sentence=False)
r_sent = evaluate_dataset("dataset_kalimat_nyata.csv", is_sentence=True)

summarize("BENCHMARK 1: 240 FRASA TANGGALID", r_phrase, has_negatives=False)
summarize("BENCHMARK 2: 120 KALIMAT NYATA HELD-OUT", r_sent, has_negatives=True)

# Save CSVs
for fname, data in [("hasil_tahap2_frasa.csv", r_phrase), ("hasil_tahap2_kalimat.csv", r_sent)]:
    with (ROOT / fname).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader()
        w.writerows(data)
print("\nSaved hasil_tahap2_frasa.csv and hasil_tahap2_kalimat.csv")
