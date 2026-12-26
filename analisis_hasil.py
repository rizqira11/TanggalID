import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
py_rows = json.loads((ROOT / "hasil_python.json").read_text(encoding="utf-8"))
js_rows = json.loads((ROOT / "hasil_js.json").read_text(encoding="utf-8"))
all_rows = py_rows + js_rows

# Save combined CSV
csv_out = ROOT / "hasil_evaluasi.csv"
with csv_out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f,
        fieldnames=["id", "category", "granularity", "text", "expected", "note", "parser", "predicted", "status", "tz_detected"],
    )
    w.writeheader()
    w.writerows(all_rows)

def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return (max(0.0, center - half) * 100, min(1.0, center + half) * 100)

parsers = []
for r in all_rows:
    if r["parser"] not in parsers:
        parsers.append(r["parser"])

cats = []
for r in all_rows:
    if r["category"] not in cats:
        cats.append(r["category"])

by_parser = defaultdict(list)
for r in all_rows:
    by_parser[r["parser"]].append(r)

print("=== RINGKASAN GLOBAL (N=240) ===")
print(f"{'Parser':<26} {'OK':>4} {'%OK':>6} {'CI95':>13} {'SALAH':>6} {'%SALAH':>7} {'KOSONG':>7} {'Silent/NonEmpty':>16}")
summary_rows = []
for p in parsers:
    rs = by_parser[p]
    n = len(rs)
    ok = sum(1 for x in rs if x["status"] == "OK")
    sal = sum(1 for x in rs if x["status"] == "SALAH")
    kos = sum(1 for x in rs if x["status"] == "KOSONG")
    lo, hi = wilson(ok, n)
    non_empty = ok + sal
    ser = (sal / non_empty * 100) if non_empty else 0.0
    print(f"{p:<26} {ok:>4} {ok/n*100:>5.1f}% [{lo:4.1f}-{hi:4.1f}%] {sal:>6} {sal/n*100:>6.1f}% {kos:>7} {ser:>15.1f}%")
    summary_rows.append((p, ok, n, lo, hi, sal, kos, ser))

print("\n=== AKURASI (%) PER KATEGORI (OK / 30) ===")
header = f"{'Parser':<24} " + " ".join(f"{c.split('_')[0]:>5}" for c in cats)
print(header)
for p in parsers:
    rs = by_parser[p]
    vals = []
    for c in cats:
        sub = [x for x in rs if x["category"] == c]
        ok = sum(1 for x in sub if x["status"] == "OK")
        vals.append(f"{ok:>2}/30")
    print(f"{p:<24} " + " ".join(f"{v:>5}" for v in vals))

print("\n=== SALAH DIAM-DIAM (SALAH / 30) PER KATEGORI ===")
print(header)
for p in parsers:
    rs = by_parser[p]
    vals = []
    for c in cats:
        sub = [x for x in rs if x["category"] == c]
        sal = sum(1 for x in sub if x["status"] == "SALAH")
        vals.append(f"{sal:>2}/30")
    print(f"{p:<24} " + " ".join(f"{v:>5}" for v in vals))

print("\n=== SUB-ANALISIS C3 (DMY TIDAK AMBIGU vs RAWAN MDY, masing-masing 15) ===")
for p in ["dateparser_id_default", "dateparser_id_DMY", "dateparser_auto", "chrono_id_casual", "chrono_id_strict", "any_date_parser_id", "dateutil_dmy_baseline"]:
    rs = [x for x in by_parser[p] if x["category"] == "C3_Format_Numerik_DMY"]
    unamb = [x for x in rs if "rawan MDY" not in x["note"]]
    amb = [x for x in rs if "rawan MDY" in x["note"]]
    u_ok = sum(1 for x in unamb if x["status"] == "OK")
    u_sal = sum(1 for x in unamb if x["status"] == "SALAH")
    a_ok = sum(1 for x in amb if x["status"] == "OK")
    a_sal = sum(1 for x in amb if x["status"] == "SALAH")
    print(f"{p:<24} TidakAmbigu: OK={u_ok:>2}/15 SALAH={u_sal:>2} | RawanMDY: OK={a_ok:>2}/15 SALAH={a_sal:>2}")

print("\n=== SUB-ANALISIS C7 (ZONA WAKTU WIB/WITA/WIT: WALL-CLOCK OK vs TZ DETECTED) ===")
for p in ["dateparser_id_default", "dateparser_id_DMY", "chrono_id_casual", "chrono_id_strict", "any_date_parser_id"]:
    rs = [x for x in by_parser[p] if x["category"] == "C7_Zona_Waktu_ID"]
    ok = sum(1 for x in rs if x["status"] == "OK")
    sal = sum(1 for x in rs if x["status"] == "SALAH")
    tz = sum(1 for x in rs if x["tz_detected"])
    print(f"{p:<24} WallClock OK={ok:>2}/30 SALAH={sal:>2} | TZ terdeteksi={tz:>2}/30")

print("\n=== CONTOH SALAH DIAM-DIAM PADA PARSER BERDUKUNGAN ID ===")
for p in ["dateparser_id_DMY", "chrono_id_casual"]:
    sals = [x for x in by_parser[p] if x["status"] == "SALAH"]
    print(f"\n-- {p} ({len(sals)} kasus SALAH) --")
    for x in sals[:15]:
        print(f"  [{x['category']}] {x['text']!r} -> harap {x['expected']}, dapat {x['predicted']}")
