import csv
import json
from datetime import datetime
from pathlib import Path
import dateparser
from dateutil import parser as du_parser
import parsedatetime as pdt
import datefinder

BASE = datetime(2026, 12, 25, 10, 0)
ROOT = Path(__file__).parent

pdt_cal = pdt.Calendar()

def fmt_dt(dt, gran):
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%d %H:%M" if gran == "datetime" else "%Y-%m-%d")

def eval_dateparser_id(text, gran):
    r = dateparser.parse(text, languages=["id"], settings={"RELATIVE_BASE": BASE})
    tz_detected = (r.tzinfo is not None) if r else False
    return fmt_dt(r, gran), tz_detected

def eval_dateparser_id_dmy(text, gran):
    r = dateparser.parse(
        text,
        languages=["id"],
        settings={"RELATIVE_BASE": BASE, "DATE_ORDER": "DMY"},
    )
    tz_detected = (r.tzinfo is not None) if r else False
    return fmt_dt(r, gran), tz_detected

def eval_dateparser_auto(text, gran):
    r = dateparser.parse(text, settings={"RELATIVE_BASE": BASE})
    tz_detected = (r.tzinfo is not None) if r else False
    return fmt_dt(r, gran), tz_detected

def eval_dateutil_dmy(text, gran):
    try:
        r = du_parser.parse(text, default=BASE, dayfirst=True, fuzzy=True)
        tz_detected = r.tzinfo is not None
        return fmt_dt(r, gran), tz_detected
    except Exception:
        return None, False

def eval_parsedatetime(text, gran):
    try:
        r, ctx = pdt_cal.parseDT(text, sourceTime=BASE)
        if ctx.accuracy == 0:
            return None, False
        return fmt_dt(r, gran), False
    except Exception:
        return None, False

def eval_datefinder(text, gran):
    try:
        matches = list(datefinder.find_dates(text, base_date=BASE))
        if not matches:
            return None, False
        r = matches[0]
        return fmt_dt(r, gran), (r.tzinfo is not None)
    except Exception:
        return None, False

PARSERS = {
    "dateparser_id_default": eval_dateparser_id,
    "dateparser_id_DMY": eval_dateparser_id_dmy,
    "dateparser_auto": eval_dateparser_auto,
    "dateutil_dmy_baseline": eval_dateutil_dmy,
    "parsedatetime_baseline": eval_parsedatetime,
    "datefinder_baseline": eval_datefinder,
}

rows = []
with (ROOT / "dataset_tanggalid.csv").open(encoding="utf-8") as f:
    cases = list(csv.DictReader(f))

for case in cases:
    for pname, fn in PARSERS.items():
        try:
            pred, tz_det = fn(case["text"], case["granularity"])
        except Exception:
            pred, tz_det = None, False
        if pred is None:
            status = "KOSONG"
        elif pred == case["expected"]:
            status = "OK"
        else:
            status = "SALAH"
        rows.append({
            "id": case["id"],
            "category": case["category"],
            "granularity": case["granularity"],
            "text": case["text"],
            "expected": case["expected"],
            "note": case["note"],
            "parser": pname,
            "predicted": pred or "",
            "status": status,
            "tz_detected": tz_det,
        })

out = ROOT / "hasil_python.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Saved {len(rows)} Python evaluations to {out}")
