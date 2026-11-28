"""Build the README's code-drawn figures from the repository itself.

    uv run python docs/brand/build.py

Writes, in a light and a dark variant (no extra dependency beyond PyYAML):

- ``docs/img/how-it-works-{light,dark}.svg``: the benchmark's flow, from the NYC 311 API
  to the evidence files;
- ``docs/img/verdict-{light,dark}.svg``: the pre-registered "practically competitive"
  rule, gate by gate, for ``ai_forecast`` v2 against tuned Prophet.

Every number drawn here is read from a committed file: ``evidence/leaderboard.csv``,
``evidence/final_three_model_summary_20260929.json``, ``evidence/freeze_manifest.json``,
``evidence/development_tuning_full_20260929/manifest.json``, ``conf/benchmark.yaml``,
the evaluation Silver payload and ``src/nyc311_forecast/evaluation/splits.py``. The rule's
thresholds are the ones in ``docs/design/03_BENCHMARK_PROTOCOL.md`` and
``src/nyc311_forecast/final_benchmark.py``; the script checks its verdict against the one
stored in the summary and stops if they disagree.

The raster figures under ``portfolio/`` are drawn by the scripts listed in
``portfolio/README.md``; this script does not touch them.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence"
IMG = ROOT / "docs" / "img"

LEADERBOARD = EVIDENCE / "leaderboard.csv"
SUMMARY = EVIDENCE / "final_three_model_summary_20260929.json"
FREEZE = EVIDENCE / "freeze_manifest.json"
TUNING = EVIDENCE / "development_tuning_full_20260929" / "manifest.json"
CONFIG = ROOT / "conf" / "benchmark.yaml"
SILVER = ROOT / "data" / "silver" / "evaluation-silver-20260929" / "daily_requests.jsonl"
SPLITS = ROOT / "src" / "nyc311_forecast" / "evaluation" / "splits.py"

# The pre-registered rule (docs/design/03_BENCHMARK_PROTOCOL.md, "Decision policy";
# applied in src/nyc311_forecast/final_benchmark.py). Checked against the stored verdict.
MAX_WAPE_RELATIVE_TO_PROPHET = 0.05
MAX_ABS_BIAS_GAP_PP = 2.0
MIN_CELL_COVERAGE = 0.95

THEMES = {
    "light": {
        "bg": "#f7f5f0", "card": "#ffffff", "ink": "#1e2a32", "muted": "#5b6670",
        "line": "#d9d4c7", "base": "#9aa3ab", "accent": "#c2672f", "accent_soft": "#f6e4d7",
        "pass": "#1f5f8b", "pass_soft": "#dde8f1",
    },
    "dark": {
        "bg": "#0d1117", "card": "#161b22", "ink": "#e6edf3", "muted": "#9aa7b4",
        "line": "#30363d", "base": "#6e7781", "accent": "#e08a52", "accent_soft": "#3a2417",
        "pass": "#6ea8d8", "pass_soft": "#16293a",
    },
}

SANS = "Segoe UI, -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Consolas, Menlo, monospace"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------- facts


def facts() -> dict:
    """Read every number the figures draw from committed files."""
    with LEADERBOARD.open(encoding="utf-8", newline="") as fh:
        board = {row["model_id"]: row for row in csv.DictReader(fh)}
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    tuning = json.loads(TUNING.read_text(encoding="utf-8"))
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))

    days: dict[str, int] = {}
    with SILVER.open(encoding="utf-8") as fh:
        for line in fh:
            series = json.loads(line)["series_id"]
            days[series] = days.get(series, 0) + 1
    if len(set(days.values())) != 1:
        raise SystemExit("Silver series have different lengths; the diagram assumes one grid")

    window = re.search(r"range\((\d+)\)", SPLITS.read_text(encoding="utf-8"))
    if window is None:
        raise SystemExit("training window not found in splits.py")

    n_series = int(freeze["n_series"])
    pairs = int(summary["paired_series_origin_pairs"])
    cells_expected = sum(int(r["expected_cells"]) for r in board.values())
    cells_complete = sum(int(r["complete_cells"]) for r in board.values())
    v2, prophet = board["ai_forecast_v2"], board["prophet_tuned"]

    rule = summary["practically_competitive_rule"]
    wape_rel = float(v2["primary_median_series_wape"]) / float(
        prophet["primary_median_series_wape"]) - 1
    bias_gap = 100 * (abs(float(v2["paired_signed_bias"]))
                      - abs(float(prophet["paired_signed_bias"])))
    coverage = int(v2["complete_cells"]) / int(v2["expected_cells"])
    meets = (wape_rel <= MAX_WAPE_RELATIVE_TO_PROPHET and bias_gap <= MAX_ABS_BIAS_GAP_PP
             and coverage >= MIN_CELL_COVERAGE)
    if (abs(wape_rel - rule["primary_wape_relative_to_prophet"]) > 1e-9
            or abs(bias_gap - rule["abs_bias_gap_pp"]) > 1e-9
            or abs(coverage - rule["native_cell_coverage"]) > 1e-9
            or meets != rule["meets_practically_competitive_rule"]):
        raise SystemExit("leaderboard.csv and the stored rule verdict disagree")

    return {
        "n_series": n_series,
        "n_models": len(freeze["models"]),
        "n_origins": pairs // n_series,
        "horizon": int(config["horizon_days"]),
        "silver_days": next(iter(days.values())),
        "window": int(window.group(1)),
        "n_trials": int(tuning["n_trials"]),
        "cells_expected": cells_expected,
        "cells_complete": cells_complete,
        "v2_complete": int(v2["complete_cells"]),
        "v2_expected": int(v2["expected_cells"]),
        "wins": summary["series_lowest_wape_counts"]["ai_forecast_v2"],
        "wape_rel": wape_rel,
        "bias_gap": bias_gap,
        "v2_bias": float(v2["paired_signed_bias"]),
        "prophet_bias": float(prophet["paired_signed_bias"]),
        "coverage": coverage,
        "meets": meets,
    }


# --------------------------------------------------------------------------- diagram


def box(p, t, x, y, w, h, title, sub, *, fill=None, stroke=None, title_col=None, note=None):
    """A card with its text block centred vertically. ``note`` is an emphasised last line."""
    p.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill or t["card"]}" '
        f'stroke="{stroke or t["line"]}" stroke-width="1.5"/>'
    )
    lines = len(sub) + (len(note) if note else 0)
    block = 20 + 17 * lines + (6 if note else 0)
    ty = y + (h - block) / 2 + 15
    p.append(
        f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" font-family="{SANS}" font-size="15" '
        f'font-weight="600" fill="{title_col or t["ink"]}">{esc(title)}</text>'
    )
    for k, line in enumerate(sub):
        p.append(
            f'<text x="{x + w / 2}" y="{ty + 22 + k * 17}" text-anchor="middle" font-family="{SANS}" '
            f'font-size="12.5" fill="{t["muted"]}">{esc(line)}</text>'
        )
    for k, line in enumerate(note or []):
        p.append(
            f'<text x="{x + w / 2}" y="{ty + 28 + (len(sub) + k) * 17}" text-anchor="middle" '
            f'font-family="{SANS}" font-size="12.5" font-weight="600" '
            f'fill="{title_col or t["ink"]}">{esc(line)}</text>'
        )


def arrow(p, t, x1, y1, x2, y2, colour=None):
    c = colour or t["muted"]
    p.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{c}" stroke-width="1.8" fill="none"/>')
    if y1 == y2:
        s = 1 if x2 > x1 else -1
        p.append(f'<path d="M{x2},{y2} l{-8 * s},-5 l0,10 z" fill="{c}"/>')
    else:
        s = 1 if y2 > y1 else -1
        p.append(f'<path d="M{x2},{y2} l-5,{-8 * s} l10,0 z" fill="{c}"/>')


def diagram_svg(theme: str, f: dict) -> str:
    t = THEMES[theme]
    w, h = 1200, 468
    p = [
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         'role="img" aria-label="How the benchmark runs: public 311 data becomes a hashed daily '
         'Silver table; a freeze gate locks the protocol before 2025 data is downloaded; three '
         'models forecast the same grid; every cell is scored and stored as evidence">'),
        f'<rect width="{w}" height="{h}" rx="16" fill="{t["bg"]}"/>',
    ]
    bw, gap, top, bh, vgap = 200, 40, 64, 96, 34
    xs = [20 + i * (bw + gap) for i in range(5)]
    ys = [top + i * (bh + vgap) for i in range(3)]
    bottom = ys[2] + bh
    mids = [y + bh / 2 for y in ys]

    heads = ["1 · DATA", "2 · FREEZE", f"3 · MODELS · last {f['window']:,} days each",
             "4 · SCORING", "5 · OUTPUTS"]
    for x, head in zip(xs, heads, strict=True):
        p.append(
            f'<text x="{x}" y="{top - 22}" font-family="{SANS}" font-size="12" font-weight="600" '
            f'letter-spacing="0.8" fill="{t["muted"]}">{esc(head)}</text>'
        )

    # 1 · data, top to bottom
    box(p, t, xs[0], ys[0], bw, bh, "NYC 311 API", ["NYC Open Data,", "311 Service Requests"])
    box(p, t, xs[0], ys[1], bw, bh, "Monthly snapshots", ["reconciled against the", "source and hashed"])
    box(p, t, xs[0], ys[2], bw, bh, "Daily Silver",
        [f"{f['n_series']} series × {f['silver_days']:,} days,", "aggregates only"])
    arrow(p, t, xs[0] + bw / 2, ys[0] + bh, xs[0] + bw / 2, ys[1] - 4)
    arrow(p, t, xs[0] + bw / 2, ys[1] + bh, xs[0] + bw / 2, ys[2] - 4)

    # 2 · freeze gate, full height
    box(p, t, xs[1], ys[0], bw, bottom - ys[0], "Freeze gate",
        ["protocol, config, series,", "tuning and the 2024", "development run are", "hash-locked before any",
         "2025 data is downloaded"],
        fill=t["accent_soft"], stroke=t["accent"], title_col=t["accent"],
        note=["Every later stage", "re-checks the hashes", "and refuses to run", "if one has changed"])
    arrow(p, t, xs[0] + bw, mids[2], xs[1] - 4, mids[2])

    # 3 · models
    box(p, t, xs[2], ys[0], bw, bh, "ai_forecast v2", ["one SQL call in a", "serverless SQL warehouse"])
    box(p, t, xs[2], ys[1], bw, bh, "Tuned Prophet",
        [f"{f['n_trials']} Optuna trials per", "series, tuned on 2024 only"])
    box(p, t, xs[2], ys[2], bw, bh, "Weekly naïve", ["repeats the last", "observed week"])
    for m in mids:
        arrow(p, t, xs[1] + bw, m, xs[2] - 4, m)

    # 4 · scoring, full height
    box(p, t, xs[3], ys[0], bw, bottom - ys[0], "Fixed-grid scoring",
        [f"{f['n_series']} series × {f['n_origins']} origins", f"× {f['horizon']} days × {f['n_models']} models",
         "error, bias and 80%", "interval coverage;", "failed attempts are kept,", "never dropped"],
        note=[f"{f['cells_complete']}/{f['cells_expected']} cells complete"])
    for m in mids:
        arrow(p, t, xs[2] + bw, m, xs[3] - 4, m)

    # 5 · outputs
    oh = (bottom - ys[0] - vgap) / 2
    oys = [ys[0], ys[0] + oh + vgap]
    box(p, t, xs[4], oys[0], bw, oh, "Delta + AI/BI dashboard",
        ["runs, attempts, forecasts", "and scores in Unity", "Catalog; the dashboard", "reads stored rows only"])
    box(p, t, xs[4], oys[1], bw, oh, "evidence/",
        ["leaderboard, claims ledger,", "release manifest; every", "headline recomputed", "three ways"],
        stroke=t["pass"], title_col=t["pass"])
    for oy in oys:
        arrow(p, t, xs[3] + bw, oy + oh / 2, xs[4] - 4, oy + oh / 2)

    p.append(
        f'<text x="20" y="{h - 16}" font-family="{SANS}" font-size="12" fill="{t["muted"]}">'
        "Numbers read from evidence/freeze_manifest.json, evidence/leaderboard.csv, conf/benchmark.yaml "
        "and the committed Silver payload by docs/brand/build.py.</text>"
    )
    p.append("</svg>")
    return "\n".join(p)


# --------------------------------------------------------------------------- verdict


def verdict_svg(theme: str, f: dict) -> str:
    t = THEMES[theme]
    w, h = 1000, 492
    left, scale_w = 310, 420
    p = [
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         'role="img" aria-label="The pre-registered rule, gate by gate: ai_forecast v2 passes on '
         'error and on completed cells, fails on bias, and so does not qualify">'),
        f'<rect width="{w}" height="{h}" rx="14" fill="{t["card"]}" stroke="{t["line"]}"/>',
        (f'<text x="32" y="44" font-family="{SANS}" font-size="20" font-weight="600" '
         f'fill="{t["ink"]}">The rule written before the test: two gates pass, the bias gate fails</text>'),
        (f'<text x="32" y="70" font-family="{SANS}" font-size="13.5" fill="{t["muted"]}">'
         "ai_forecast v2 against tuned Prophet on 2025 data. It must clear all three gates to count "
         "as practically competitive.</text>"),
    ]

    def pct(v: float, signed: bool = False) -> str:
        return f"{v * 100:+.1f}%" if signed else f"{v * 100:.1f}%"

    gates = [
        {
            "label": "Error vs tuned Prophet",
            "hint": "median series WAPE, relative",
            "rule": f"pass if at most {MAX_WAPE_RELATIVE_TO_PROPHET * 100:.0f}% worse",
            "lo": -0.20, "hi": 0.20, "threshold": MAX_WAPE_RELATIVE_TO_PROPHET,
            "pass_side": "low", "value": f["wape_rel"],
            "shown": f"{abs(f['wape_rel']) * 100:.1f}% better",
            "ticks": [(-0.2, "−20%"), (0.0, "0"), (0.2, "+20%")],
        },
        {
            "label": "Bias vs tuned Prophet",
            "hint": f"|{pct(f['v2_bias'], True)}| v2 against |{pct(f['prophet_bias'], True)}| Prophet",
            "rule": f"pass if at most {MAX_ABS_BIAS_GAP_PP:.0f} points worse",
            "lo": 0.0, "hi": 16.0, "threshold": MAX_ABS_BIAS_GAP_PP,
            "pass_side": "low", "value": f["bias_gap"],
            "shown": f"{f['bias_gap']:.1f} points worse",
            "ticks": [(0.0, "0"), (8.0, "8 pts"), (16.0, "16 pts")],
        },
        {
            "label": "Completed cells (v2)",
            "hint": f"{f['v2_complete']}/{f['v2_expected']} series-origins",
            "rule": f"pass if at least {MIN_CELL_COVERAGE * 100:.0f}%",
            "lo": 0.80, "hi": 1.00, "threshold": MIN_CELL_COVERAGE,
            "pass_side": "high", "value": f["coverage"],
            "shown": pct(f["coverage"]).replace(".0%", "%"),
            "ticks": [(0.8, "80%"), (0.9, "90%"), (1.0, "100%")],
        },
    ]

    top, row_h = 104, 92
    for i, g in enumerate(gates):
        y = top + i * row_h
        ok = g["value"] <= g["threshold"] if g["pass_side"] == "low" else g["value"] >= g["threshold"]
        col, soft = (t["pass"], t["pass_soft"]) if ok else (t["accent"], t["accent_soft"])

        def sx(v: float, g=g) -> float:
            return left + scale_w * (v - g["lo"]) / (g["hi"] - g["lo"])

        p.append(
            f'<text x="32" y="{y + 22}" font-family="{SANS}" font-size="15" font-weight="600" '
            f'fill="{t["ink"]}">{esc(g["label"])}</text>'
            f'<text x="32" y="{y + 42}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">'
            f'{esc(g["hint"])}</text>'
            f'<text x="32" y="{y + 60}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">'
            f'{esc(g["rule"])}</text>'
        )
        # the scale: pass zone shaded, threshold marked, measured value as a dot
        ly = y + 26
        tx = sx(g["threshold"])
        zx, zw = (left, tx - left) if g["pass_side"] == "low" else (tx, left + scale_w - tx)
        p.append(f'<rect x="{left}" y="{ly - 9}" width="{scale_w}" height="18" rx="4" fill="{t["line"]}" opacity="0.45"/>')
        p.append(f'<rect x="{zx:.1f}" y="{ly - 9}" width="{zw:.1f}" height="18" rx="4" fill="{t["pass_soft"]}"/>')
        p.append(f'<path d="M{tx:.1f},{ly - 15} L{tx:.1f},{ly + 15}" stroke="{t["ink"]}" stroke-width="1.6" stroke-dasharray="3 3"/>')
        for v, lab in g["ticks"]:
            p.append(
                f'<text x="{sx(v):.1f}" y="{ly + 32}" text-anchor="middle" font-family="{MONO}" '
                f'font-size="11.5" fill="{t["muted"]}">{lab}</text>'
            )
        vx = sx(min(max(g["value"], g["lo"]), g["hi"]))
        p.append(f'<circle cx="{vx:.1f}" cy="{ly}" r="8" fill="{col}" stroke="{t["card"]}" stroke-width="2"/>')
        # the outcome, right of the scale
        rx = left + scale_w + 30
        p.append(
            f'<rect x="{rx}" y="{ly - 14}" width="58" height="26" rx="6" fill="{soft}" stroke="{col}"/>'
            f'<text x="{rx + 29}" y="{ly + 4}" text-anchor="middle" font-family="{SANS}" font-size="13" '
            f'font-weight="700" fill="{col}">{"PASS" if ok else "FAIL"}</text>'
            f'<text x="{rx + 72}" y="{ly + 5}" font-family="{MONO}" font-size="13.5" fill="{t["ink"]}">'
            f'{esc(g["shown"])}</text>'
        )

    vy = top + 3 * row_h + 8
    p.append(
        f'<rect x="32" y="{vy}" width="{w - 64}" height="54" rx="10" fill="{t["accent_soft"]}"/>'
        f'<text x="50" y="{vy + 23}" font-family="{SANS}" font-size="14.5" font-weight="600" '
        f'fill="{t["accent"]}">'
        f'{"Meets the rule" if f["meets"] else "Does not qualify as a drop-in replacement yet"}</text>'
        f'<text x="50" y="{vy + 43}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">'
        f"Most accurate on {f['wins']} of {f['n_series']} series, yet it forecast "
        f"{abs(f['v2_bias']) * 100:.1f}% less demand than arrived, pooled over all "
        f"{f['v2_expected']} series-origins.</text>"
    )
    p.append(
        f'<text x="32" y="{h - 18}" font-family="{SANS}" font-size="12" fill="{t["muted"]}">'
        "Source: evidence/leaderboard.csv and evidence/final_three_model_summary_20260929.json; "
        "rule from docs/design/03_BENCHMARK_PROTOCOL.md.</text>"
    )
    p.append("</svg>")
    return "\n".join(p)


def main() -> None:
    f = facts()
    IMG.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (IMG / f"how-it-works-{theme}.svg").write_text(
            diagram_svg(theme, f) + "\n", encoding="utf-8", newline="\n")
        (IMG / f"verdict-{theme}.svg").write_text(
            verdict_svg(theme, f) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
