"""Conversion card data: python3 kpi/conv_refresh.py rows.json "<snapshot_completed_at>"  (see ../CONVERSION.md)"""
import json, sys, pathlib, re
raw = open(sys.argv[1]).read()
try:
    d = json.loads(raw)
    if isinstance(d, list) and d and isinstance(d[0], dict) and "text" in d[0]: raw = d[0]["text"]; d = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
except Exception:
    d = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
rows = d["rows"] if isinstance(d, dict) else d
rows = [r[:8] for r in rows]
assert len(rows) > 150 and {r[0] for r in rows} >= {"c1", "c2", "c3", "c4", "spd", "fc", "me1", "wait"}, "conversion pull looks incomplete"
out = pathlib.Path(__file__).with_name("conv.json")
out.write_text(json.dumps({"snap": sys.argv[2], "rows": rows}, separators=(",", ":")))
print("conv.json", len(rows), "rows")
