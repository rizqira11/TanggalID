const fs = require("fs");
const chrono = require("chrono-node");

const BASE = new Date(2026, 11, 25, 10, 0, 0);

function pad(n) {
  return String(n).padStart(2, "0");
}

function fmt(comp, gran) {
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

const input = JSON.parse(fs.readFileSync(0, "utf-8"));
const out = input.map((item) => {
  try {
    const res = chrono.id.casual.parse(item.text, BASE);
    if (!res || res.length === 0) return { pred: null, matched: "" };
    return {
      pred: fmt(res[0].start, item.granularity === "none" ? "date" : item.granularity),
      matched: res[0].text,
    };
  } catch (e) {
    return { pred: null, matched: "" };
  }
});

process.stdout.write(JSON.stringify(out));
