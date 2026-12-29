"""Lit le plan Excel et génère plan.json + index.html (données embarquées).

Usage : python build_plan.py [chemin_excel]
"""
import base64
import json
import re
import sys
from datetime import datetime, timedelta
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


def km_done(text):
    """Km courus, lus sur les lignes de total de "Realise" (None si absent)."""
    found = re.findall(r"^\s*(?:(?:Footing|Course|Sortie|Trail)[^:\n]*:\s*)?(\d+(?:[.,]\d+)?) km en ", text, re.M)
    return round(sum(float(k.replace(",", ".")) for k in found), 2) if found else None


def txt(v):
    return "" if v is None else str(v).strip()


DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def computed_date(formula, race, cell):
    """Recalcule une date quand Excel n'a pas enregistré le résultat de la formule."""
    m = re.fullmatch(r"=Parametres!\$B\$2-6-7\*\((\d+)-A(\d+)\)(?:\+(\d+))?", str(formula).replace(" ", ""))
    if not m or not isinstance(race, datetime):
        sys.exit(f"Date illisible en {cell} : ouvrez le fichier dans Excel, enregistrez-le puis relancez.")
    total, week = int(m[1]), int(cell.parent.cell(int(m[2]), 1).value)
    return race - timedelta(days=6 + 7 * (total - week) - int(m[3] or 0))


def main():
    xlsx = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX
    wb = openpyxl.load_workbook(xlsx, data_only=True)

    formulas = openpyxl.load_workbook(xlsx)
    race = formulas["Parametres"]["B2"].value

    def date_of(cell):
        if isinstance(cell.value, datetime):
            return cell.value
        f = formulas[cell.parent.title][cell.coordinate]
        return computed_date(f.value, race, f)

    weeks, phase_colors = {}, {}
    for r in wb["Vue semaine"].iter_rows(min_row=2):
        if not isinstance(r[0].value, (int, float)):
            continue  # ligne Total
        phase = txt(r[3].value)
        start = date_of(r[1])
        if color(r[3]):
            phase_colors[phase] = color(r[3])
        weeks[int(r[0].value)] = {
            "num": int(r[0].value), "start": iso(start), "end": iso(start + timedelta(days=6)),
            "phase": phase, "volume": r[4].value, "longRun": r[5].value,
            "goal": txt(r[6].value), "days": [],
        }

    type_colors = {}
    for r in wb["Seances"].iter_rows(min_row=2):
        if not isinstance(r[0].value, (int, float)):
            continue
        typ = txt(r[4].value)
        if color(r[4]):
            type_colors[typ] = color(r[4])
        date = date_of(r[1])
        if int(r[0].value) not in weeks:
            sys.exit(f"Semaine {int(r[0].value)} absente de l'onglet Vue semaine.")
        weeks[int(r[0].value)]["days"].append({
            "date": iso(date), "day": txt(r[2].value) or DAYS[date.weekday()], "title": txt(r[3].value),
            "type": typ, "content": txt(r[5].value), "pace": txt(r[6].value),
            "hr": txt(r[7].value), "bike": txt(r[8].value), "km": num(r[9].value),
            "done": txt(r[10].value) if len(r) > 10 else "",
            "analysis": txt(r[11].value) if len(r) > 11 else "",
            "pct": pct(r[12].value) if len(r) > 12 else None,
            "note": note(r[13].value) if len(r) > 13 else None,
        })

    for w in weeks.values():  # totaux non enregistrés : mêmes règles que les formules Excel
        if w["volume"] is None:
            w["volume"] = round(sum(d["km"] for d in w["days"]), 3)
        if w["longRun"] is None:
            w["longRun"] = round(sum(d["km"] for d in w["days"] if d["day"] == "Dimanche"), 3)

    for w in weeks.values():
        total = 0
        for d in w["days"]:
            km = km_done(d["done"])
            if d["done"] and d["km"] and km is None and d["type"] != "Repos":
                print(f"Attention : km realises introuvables le {d['date']}")
            total += km or 0
        w["done"] = round(total, 2)
        if total:
            print(f"Semaine {w['num']} : {w['done']} km realises / {w['volume']} prevus")

    data = {"weeks": [weeks[k] for k in sorted(weeks)],
            "phaseColors": phase_colors, "typeColors": type_colors}
    js = json.dumps(data, ensure_ascii=False)
    (HERE / "plan.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    app = (HERE / "app.js").read_text(encoding="utf-8")
    html = tpl.replace("/*PLAN_DATA*/null", js).replace("/*APP_JS*/", app)
    html = html.replace("/*LOGO*/", base64.b64encode((HERE / "logo.png").read_bytes()).decode())
    (HERE / "index.html").write_text(html, encoding="utf-8")
    n = sum(len(w["days"]) for w in data["weeks"])
    print(f"{len(data['weeks'])} semaines, {n} séances. Phases: {phase_colors}")


if __name__ == "__main__":
    main()
