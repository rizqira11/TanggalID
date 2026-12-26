import csv
import json
import math
import subprocess
from datetime import datetime
from pathlib import Path
import dateparser
from dateparser.search import search_dates
from normalizer_id import normalize_id_temporal

ROOT = Path(__file__).parent


with (ROOT / "dataset_berita_publik.csv").open(encoding="utf-8") as f:
    cases=list(csv.DictReader(f))
with (ROOT / "teks_lokal.csv").open(encoding="utf-8") as f:
    texts={r["id"]:r["text"] for r in csv.DictReader(f)}
for row in cases:
    row["text"]=texts[row["id"]]
    assert row["text"].strip()
# Run chrono-node with per-item DCT!
js_script = """
const fs = require("fs");
const chrono = require("./js_eval/node_modules/chrono-node");
function pad(n){return String(n).padStart(2,"0");}
function fmt(comp, gran){
  const y=comp.get("year"), m=comp.get("month"), d=comp.get("day");
  if(y==null||m==null||d==null) return null;
  if(gran==="datetime"){
    const h=comp.get("hour")??0, min=comp.get("minute")??0;
    return `${y}-${pad(m)}-${pad(d)} ${pad(h)}:${pad(min)}`;
  }
  return `${y}-${pad(m)}-${pad(d)}`;
}
const items = JSON.parse(fs.readFileSync(0,"utf-8"));
const out = items.map(it => {
  const [dp, tp] = it.dct.split(" ");
  const [Y,M,D] = dp.split("-").map(Number);
  const [H,Mi] = tp.split(":").map(Number);
  const base = new Date(Y, M-1, D, H, Mi, 0);
  try{
    const res = chrono.id.casual.parse(it.text, base);
    if(!res || !res.length) return null;
    return fmt(res[0].start, it.granularity==="none"?"date":it.granularity);
  }catch(e){ return null; }
});
process.stdout.write(JSON.stringify(out));
"""

def run_chrono(items):
    p = subprocess.run(["node", "-e", js_script], input=json.dumps(items, ensure_ascii=False), text=True, capture_output=True, check=True)
    return json.loads(p.stdout)

def eval_dp(text, dct_str, gran):
    base = datetime.strptime(dct_str, "%Y-%m-%d %H:%M")
    res = search_dates(text, languages=["id"], settings={"RELATIVE_BASE": base})
    if not res:
        return None
    dt = res[0][1]
    return dt.strftime("%Y-%m-%d %H:%M" if gran == "datetime" else "%Y-%m-%d")

def score(pred, exp, gran):
    if gran == "none":
        return "TN" if pred is None else "FP"
    if pred is None:
        return "KOSONG"
    return "OK" if pred == exp else "SALAH"

def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/d
    return (max(0, c-h)*100, min(1, c+h)*100)

def mcnemar_p(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k+1)) * (0.5**n))

norm_texts = [normalize_id_temporal(c["text"]) for c in cases]
ch_raw = run_chrono([{"text": c["text"], "dct": c["dct"], "granularity": c["granularity"]} for c in cases])
ch_norm = run_chrono([{"text": nt, "dct": c["dct"], "granularity": c["granularity"]} for nt, c in zip(norm_texts, cases)])

rows = []
for idx, c in enumerate(cases):
    nt = norm_texts[idx]
    preds = {
        "dateparser_raw": eval_dp(c["text"], c["dct"], c["granularity"]),
        "dateparser_norm": eval_dp(nt, c["dct"], c["granularity"]),
        "chrono_raw": ch_raw[idx],
        "chrono_norm": ch_norm[idx],
    }
    row = dict(c)
    row["normalized"] = nt
    for m, p in preds.items():
        row[f"{m}_pred"] = p or ""
        row[f"{m}_status"] = score(p, c["expected"], c["granularity"])
    rows.append(row)

out_csv = ROOT / "hasil_berita_lokal.csv"
with out_csv.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

pos = [r for r in rows if r["granularity"] != "none"]
neg = [r for r in rows if r["granularity"] == "none"]
print(f"\n=== BENCHMARK 3: VALIDASI EKSTERNAL BERITA PUBLIK ASLI (Pos={len(pos)}, Neg={len(neg)}) ===")
for m in ["dateparser_raw", "dateparser_norm", "chrono_raw", "chrono_norm"]:
    ok = sum(1 for r in pos if r[f"{m}_status"] == "OK")
    sal = sum(1 for r in pos if r[f"{m}_status"] == "SALAH")
    kos = sum(1 for r in pos if r[f"{m}_status"] == "KOSONG")
    fp = sum(1 for r in neg if r[f"{m}_status"] == "FP")
    lo, hi = wilson(ok, len(pos))
    print(f"{m:<18} OK={ok:>2}/{len(pos)} ({ok/len(pos)*100:5.1f}% [{lo:4.1f}-{hi:4.1f}%]) SALAH={sal:>2} KOSONG={kos:>2} | Neg FP={fp}/{len(neg)} ({fp/len(neg)*100:4.1f}%)")

for b_m, n_m in [("dateparser_raw", "dateparser_norm"), ("chrono_raw", "chrono_norm")]:
    b = sum(1 for r in pos if r[f"{b_m}_status"] != "OK" and r[f"{n_m}_status"] == "OK")
    c = sum(1 for r in pos if r[f"{b_m}_status"] == "OK" and r[f"{n_m}_status"] != "OK")
    print(f"McNemar {b_m} -> {n_m}: naik={b}, turun={c}, net=+{b-c}, exact p={mcnemar_p(b,c):.4e}")

for m in ["chrono_norm", "dateparser_norm"]:
    fails = [r for r in pos if r[f"{m}_status"] != "OK"]
    print(f"\nSisa kegagalan {m} ({len(fails)}):")
    for r in fails:
        print(f"  [{r['id']} {r[f'{m}_status']} DCT={r['dct']}] harap={r['expected']} dapat={r[f'{m}_pred']!r} | {r['text'][:110]}")
    fps = [r for r in neg if r[f"{m}_status"] == "FP"]
    if fps:
        print(f"FP {m} ({len(fps)}):")
        for r in fps:
            print(f"  [{r['id']}] dapat={r[f'{m}_pred']!r} | {r['text'][:110]}")
