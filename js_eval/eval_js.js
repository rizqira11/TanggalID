const fs = require("fs");
const path = require("path");
const chrono = require("chrono-node");
const anyDate = require("any-date-parser");

// BASE = 2026-12-25 10:00:00 local time
const BASE = new Date(2026, 11, 25, 10, 0, 0);

function pad(n) {
  return String(n).padStart(2, "0");
}

function fmtComponents(comp, gran) {
  const y = comp.get("year");
  const m = comp.get("month");
  const d = comp.get("day");
  if (y == null || m == null || d == null) return null;
  if (gran === "datetime") {
    const h = comp.get("hour") ?? 0;
    const min = comp.get("minute") ?? 0;
    return `${y}-${pad(m)}-${pad(d)} ${pad(h)}:${pad(min)}`;
  }
  return `${y}-${pad(m)}-${pad(d)}`;
}

function parseCSV(content) {
  const lines = content.trim().split(/\r?\n/);
  const headers = lines[0].split(",");
  const rows = [];
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i];
    const cols = [];
    let cur = "";
    let inQ = false;
    for (let j = 0; j < line.length; j++) {
      const ch = line[j];
      if (ch === '"') {
        inQ = !inQ;
      } else if (ch === "," && !inQ) {
        cols.push(cur);
        cur = "";
      } else {
        cur += ch;
      }
    }
    cols.push(cur);
    const obj = {};
    headers.forEach((h, idx) => (obj[h] = cols[idx] ?? ""));
    rows.push(obj);
  }
  return rows;
}

const csvPath = path.join(__dirname, "..", "dataset_tanggalid.csv");
const cases = parseCSV(fs.readFileSync(csvPath, "utf-8"));

function evalChrono(parserObj, text, gran) {
  try {
    const res = parserObj.parse(text, BASE);
    if (!res || res.length === 0) return { pred: null, tz: false };
    const start = res[0].start;
    const tz = start.isCertain("timezoneOffset");
    return { pred: fmtComponents(start, gran), tz };
  } catch (e) {
    return { pred: null, tz: false };
  }
}

function evalAnyDate(text, gran) {
  try {
    const obj = anyDate.attempt(text, "id-ID");
    if (!obj || obj.invalid) return { pred: null, tz: false };
    const y = obj.year ?? BASE.getFullYear();
    const m = obj.month;
    const d = obj.day;
    if (m == null || d == null) return { pred: null, tz: false };
    const tz = obj.offset != null;
    if (gran === "datetime") {
      const h = obj.hour ?? 0;
      const min = obj.minute ?? 0;
      return { pred: `${y}-${pad(m)}-${pad(d)} ${pad(h)}:${pad(min)}`, tz };
    }
    return { pred: `${y}-${pad(m)}-${pad(d)}`, tz };
  } catch (e) {
    return { pred: null, tz: false };
  }
}

const PARSERS = {
  chrono_id_casual: (t, g) => evalChrono(chrono.id.casual, t, g),
  chrono_id_strict: (t, g) => evalChrono(chrono.id.strict, t, g),
  chrono_en_baseline: (t, g) => evalChrono(chrono.en.casual, t, g),
  any_date_parser_id: (t, g) => evalAnyDate(t, g),
};

const outRows = [];
for (const c of cases) {
  for (const [pname, fn] of Object.entries(PARSERS)) {
    const { pred, tz } = fn(c.text, c.granularity);
    let status = "KOSONG";
    if (pred !== null) {
      status = pred === c.expected ? "OK" : "SALAH";
    }
    outRows.push({
      id: c.id,
      category: c.category,
      granularity: c.granularity,
      text: c.text,
      expected: c.expected,
      note: c.note,
      parser: pname,
      predicted: pred || "",
      status,
      tz_detected: tz,
    });
  }
}

const outPath = path.join(__dirname, "..", "hasil_js.json");
fs.writeFileSync(outPath, JSON.stringify(outRows, null, 2), "utf-8");
console.log(`Saved ${outRows.length} JS evaluations to ${outPath}`);
