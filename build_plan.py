"""Lit le plan Excel et génère plan.json + index.html (données embarquées).

Usage : python build_plan.py [chemin_excel]
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import openpyxl

HERE = Path(__file__).parent
DEFAULT_XLSX = Path(r"C:\Users\cagobian\OneDrive - THALES SA\Documents\2026\ADMIN\Cyril\Plan_Marathon_Avignon_3h50.xlsx")


def color(cell):
    rgb = cell.fill.fgColor.rgb if cell.fill and cell.fill.fill_type else None
    return "#" + rgb[-6:] if isinstance(rgb, str) and len(rgb) >= 6 else None


def iso(d):
    return d.strftime("%Y-%m-%d") if isinstance(d, datetime) else str(d)


def num(v):
    return v if isinstance(v, (int, float)) else 0


def pct(v):
    if not isinstance(v, (int, float)):
        return None
    return round(v * 100) if v <= 1 else round(v)


def note(v):
    return v if isinstance(v, (int, float)) else None


def txt(v):
    return "" if v is None else str(v).strip()


def main():
    xlsx = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX
    wb = openpyxl.load_workbook(xlsx, data_only=True)

    weeks, phase_colors = {}, {}
    for r in wb["Vue semaine"].iter_rows(min_row=2):
        if not isinstance(r[0].value, (int, float)) or not isinstance(r[1].value, datetime):
            continue  # ligne Total
        phase = txt(r[3].value)
        if color(r[3]):
            phase_colors[phase] = color(r[3])
        weeks[int(r[0].value)] = {
            "num": int(r[0].value), "start": iso(r[1].value), "end": iso(r[2].value),
            "phase": phase, "volume": num(r[4].value), "longRun": num(r[5].value),
            "goal": txt(r[6].value), "days": [],
        }

    type_colors = {}
    for r in wb["Seances"].iter_rows(min_row=2):
        if not isinstance(r[0].value, (int, float)):
            continue
        typ = txt(r[4].value)
        if color(r[4]):
            type_colors[typ] = color(r[4])
        weeks[int(r[0].value)]["days"].append({
            "date": iso(r[1].value), "day": txt(r[2].value), "title": txt(r[3].value),
            "type": typ, "content": txt(r[5].value), "pace": txt(r[6].value),
            "hr": txt(r[7].value), "bike": txt(r[8].value), "km": num(r[9].value),
            "done": txt(r[10].value) if len(r) > 10 else "",
            "analysis": txt(r[11].value) if len(r) > 11 else "",
            "pct": pct(r[12].value) if len(r) > 12 else None,
            "note": note(r[13].value) if len(r) > 13 else None,
        })

    data = {"weeks": [weeks[k] for k in sorted(weeks)],
            "phaseColors": phase_colors, "typeColors": type_colors}
    js = json.dumps(data, ensure_ascii=False)
    (HERE / "plan.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    app = (HERE / "app.js").read_text(encoding="utf-8")
    html = tpl.replace("/*PLAN_DATA*/null", js).replace("/*APP_JS*/", app)
    (HERE / "index.html").write_text(html, encoding="utf-8")
    n = sum(len(w["days"]) for w in data["weeks"])
    print(f"{len(data['weeks'])} semaines, {n} séances. Phases: {phase_colors}")


if __name__ == "__main__":
    main()
