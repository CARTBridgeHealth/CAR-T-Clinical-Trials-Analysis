"""
make_xhs_posts_04_05.py
-----------------------
Xiaohongshu post 04: the autoimmune series, one card.

  ①  where efficacy has been seen, from 2021 to 2024 (NEJM)
  ②  in vivo CAR-T: the two routes, and where the first human data stand
  ③  conditions under study next

Post 05 (in vivo on its own) was merged into post 04. The old post 05 PNGs
are no longer rebuilt.

Efficacy figures are from the NEJM 2021 letter (Mougiakakos et al.) and the
NEJM 2024 case series (Müller et al., 15 patients). In vivo first-human data
are from the MagicRNA HN2301 NEJM report (5 patients, lupus). Both are fixed
here and cited in the copy, not counted from the registry.

The share of autoimmune trials that use an in vivo approach IS counted, from
cart_trials_clean.csv and the full protocol text, and written to
data/post05_invivo.json. The count is keyword-based and approximate: it matches
"in vivo", "LNP" or "circular RNA" in the title, interventions and arm text.
It deliberately does not match "mRNA", because ex vivo mRNA-electroporated
products (e.g. Descartes-08) are not in vivo.

Output: xhs_cards/post04_infographic[_en].png
"""

import json
import os
import re

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle

from classify_cart_trials import zones
from make_xhs_infographic import (
    BG, DEEP, ROSE, ORANGE, PEACH, GREY, INK, BODY, WARN_BG, WARN_ED,
    OUT_DIR, SIZE_IN, DPI, rounded, panel, month_zh)
from make_xhs_post03 import autoimmune_trials

BASE = os.path.join(os.path.dirname(__file__), "..")
CLEAN = os.path.join(BASE, "data", "cart_trials_clean.csv")
RAW = os.path.join(BASE, "data", "cart_trials_raw.json")
FIGURES = os.path.join(BASE, "data", "trial_figures.json")
OUT_JSON = os.path.join(BASE, "data", "post05_invivo.json")

IN_VIVO = re.compile(r"in[- ]vivo|lipid nanoparticle|\bLNP\b|circular RNA", re.I)
CHIP_FILL = "#fbf1ec"


# ── counts ───────────────────────────────────────────────────────────────────

def count_in_vivo():
    df = pd.read_csv(CLEAN, low_memory=False)
    ai = autoimmune_trials(df).copy()
    with open(RAW, encoding="utf-8") as f:
        raw = {s["protocolSection"]["identificationModule"]["nctId"]: s
               for s in json.load(f)}

    def hit(i):
        if i not in raw:
            return False
        z = zones(raw[i])
        # Title and interventions/arms say what the study gives. Summaries and
        # eligibility text mention other approaches in passing, so are skipped.
        return bool(IN_VIVO.search(" | ".join(
            z[k] for k in ("title", "names", "own", "arm"))))

    ai["in_vivo"] = ai["trial_id"].map(hit)
    recent = ai[ai["start_year"] >= 2025]
    stats = {
        "autoimmune_total": int(len(ai)),
        "in_vivo": int(ai["in_vivo"].sum()),
        "in_vivo_pct": round(100 * ai["in_vivo"].mean()),
        "since_2025_total": int(len(recent)),
        "in_vivo_since_2025": int(recent["in_vivo"].sum()),
        "method": ("Keyword match (in vivo, LNP, circular RNA) in title, "
                   "interventions and arm text. Approximate; mRNA excluded "
                   "because ex vivo mRNA products are not in vivo."),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return stats


def data_month():
    with open(FIGURES, encoding="utf-8") as f:
        return json.load(f)["data_month"]


# ── shared pieces ────────────────────────────────────────────────────────────

def canvas(title, title_size):
    fig = plt.figure(figsize=(SIZE_IN, SIZE_IN), dpi=DPI)
    fig.patch.set_facecolor(BG)
    rounded(fig, 0.040, 0.905, 0.920, 0.062, DEEP, z=2)
    fig.text(0.5, 0.936, title, ha="center", va="center", fontsize=title_size,
             fontweight="bold", color="#ffffff", zorder=3)
    return fig


def caution(fig, lines, size):
    rounded(fig, 0.040, 0.108, 0.920, 0.082, WARN_BG, edge=WARN_ED, lw=1.6, z=2)
    fig.text(0.060, 0.166, "※", ha="left", va="center", fontsize=15,
             fontweight="bold", color=WARN_ED, zorder=4)
    for i, line in enumerate(lines):
        fig.text(0.086, 0.166 - i * 0.033, line, ha="left", va="center",
                 fontsize=size, color=BODY, zorder=4)


def footer(fig, EN, source, next_line, size):
    fig.text(0.040, 0.080, source, ha="left", va="center", fontsize=size,
             color=BODY)
    fig.text(0.040, 0.048,
             ("For educational purposes only; not medical advice." if EN
              else "本内容仅供医学科普，不构成诊疗建议。"),
             ha="left", va="center", fontsize=10.5, color=GREY)
    fig.text(0.960, 0.048, next_line, ha="right", va="center", fontsize=12,
             fontweight="bold", color=DEEP)


def save(fig, name, EN):
    suffix = "_en" if EN else ""
    path = os.path.join(OUT_DIR, f"{name}{suffix}.png")
    fig.savefig(path, facecolor=BG)
    plt.close(fig)
    print(f"Saved -> {path}")


def flow(fig, px, cy, labels, face, edge):
    """A row of labelled boxes joined by arrows, centred on height cy."""
    bw, bh, gap = 0.240, 0.042, 0.060
    x = px + 0.040
    for i, label in enumerate(labels):
        rounded(fig, x, cy - bh / 2, bw, bh, face, edge=edge, lw=1.2, z=3)
        fig.text(x + bw / 2, cy, label, ha="center", va="center", fontsize=10.8,
                 color=INK, zorder=4)
        if i < len(labels) - 1:
            fig.text(x + bw + gap / 2, cy, "→", ha="center", va="center",
                     fontsize=14, color=BODY, zorder=4)
        x += bw + gap


def data_month_str(EN):
    m = data_month()
    return m if EN else month_zh(m)


# ── post 04 (merged) ─────────────────────────────────────────────────────────

T04 = {
    "zh": dict(
        title="CAR-T 治自免：疗效、体内路线与下一步", title_size=23.5,
        p1="时间线与疗效（NEJM 2021 → 2024，小样本）",
        tiles=[("2021", DEEP, "首例自免 CAR-T 报道", "德国 NEJM：1 例狼疮肾炎"),
               ("15", ORANGE, "2024 NEJM 病例系列", "8 狼疮 · 3 肌炎 · 4 硬皮病"),
               ("8/8", ROSE, "狼疮患者达到缓解", "随访中位约 15 个月")],
        p2="体内 CAR-T：路线与进展",
        flow1=["采集患者 T 细胞", "体外改造", "回输患者体内"],
        flow2=["脂质纳米颗粒送 mRNA", "进入 T 细胞", "体内生成 CAR-T"],
        tiles2=[("1", DEEP, "首个体内 CAR-T 人体数据", "狼疮 5 例（HN2301）"),
                ("2026 下半年", ORANGE, "多家计划启动 MG 人体试验", "Cartesian、Tempest 等"),
                ("{pct}%", ROSE, "自身免疫试验用体内方案", "{n}/{total} 项（关键词估算）")],
        p3="下一步扩展到哪些病（均处研究阶段）",
        chips=["IgG4 相关疾病", "膜性肾病", "免疫性血小板减少",
               "视神经脊髓炎", "多发性硬化", "克罗恩病 / 溃疡性结肠炎"],
        caution=["疗效与体内数据都来自小样本研究（15 例、5 例），需要对照研究确认。",
                 "是否适合参加试验，请咨询风湿免疫科或神经内科医生。"],
        source="来源：NEJM 2021/2024；MagicRNA 公告；Avouac 等 2026；ClinicalTrials.gov",
        next="下期：CAR-T 治疗实体瘤的研究进展",
        sizes=dict(name=11.8, detail=10.5, chip=11.5, route=11.2,
                   big2=21, caution=11.6, source=10.5)),
    "en": dict(
        title="CAR-T in autoimmunity: efficacy, in vivo and next steps", title_size=18.5,
        p1="Timeline and efficacy (NEJM 2021 → 2024, small series)",
        tiles=[("2021", DEEP, "first autoimmune CAR-T case",
                "NEJM, Germany: 1 lupus nephritis patient"),
               ("15", ORANGE, "NEJM 2024 case series", "8 lupus · 3 myositis · 4 SSc"),
               ("8/8", ROSE, "lupus patients in remission",
                "median follow-up about 15 months")],
        p2="In vivo CAR-T: routes and progress",
        flow1=["Collect patient T cells", "Engineer ex vivo", "Infuse back"],
        flow2=["Lipid nanoparticle + mRNA", "Enter T cells", "CAR-T made in body"],
        tiles2=[("1", DEEP, "first human in vivo CAR-T data", "lupus, 5 patients (HN2301)"),
                ("H2 2026", ORANGE, "several companies plan MG trials", "e.g. Cartesian, Tempest"),
                ("{pct}%", ROSE, "autoimmune trials using in vivo", "{n} of {total} (keyword-based estimate)")],
        p3="Conditions under study next (none approved)",
        chips=["IgG4-related disease", "Membranous nephropathy",
               "Immune thrombocytopenia", "Neuromyelitis optica",
               "Multiple sclerosis", "Crohn's / ulcerative colitis"],
        caution=["Efficacy and in vivo data come from small series (15 and 5 patients);",
                 "controlled studies are needed. Discuss trials with your specialist."],
        source="Source: NEJM 2021/2024; MagicRNA release; Avouac et al. 2026; ClinicalTrials.gov",
        next="Next: CAR-T in solid tumours →",
        sizes=dict(name=11.2, detail=10.2, chip=10.8, route=10.4,
                   big2=22, caution=10.6, source=10.0)),
}


def build04(lang, stats):
    EN = lang == "en"
    t, z = T04[lang], T04[lang]["sizes"]
    fig = canvas(t["title"], t["title_size"])

    # ① timeline and efficacy
    px, py, pw, ph = panel(fig, 0.040, 0.685, 0.920, 0.200, "①", t["p1"], DEEP)
    tile_w = pw / 3
    for i, (big, colour, name, detail) in enumerate(t["tiles"]):
        cx = px + tile_w * (i + 0.5)
        fig.text(cx, py + 0.098, big, ha="center", va="center", fontsize=28,
                 fontweight="bold", color=colour, zorder=4)
        fig.text(cx, py + 0.054, name, ha="center", va="center",
                 fontsize=z["name"], fontweight="bold", color=INK, zorder=4)
        fig.text(cx, py + 0.022, detail, ha="center", va="center",
                 fontsize=z["detail"], color=BODY, zorder=4)
    # timeline rule joining the three milestones
    xs = [px + tile_w * (i + 0.5) for i in range(3)]
    fig.add_artist(Line2D([xs[0], xs[-1]], [py + 0.140, py + 0.140],
                          transform=fig.transFigure, color=PEACH, lw=2.0, zorder=3))
    for cx, (_, colour, _, _) in zip(xs, t["tiles"]):
        fig.add_artist(Circle((cx, py + 0.140), 0.0075, transform=fig.transFigure,
                              facecolor=colour, edgecolor="none", zorder=4))

    # ② in vivo: two flows, then first-human data and trial status
    px, py, pw, ph = panel(fig, 0.040, 0.375, 0.920, 0.300, "②", t["p2"], ORANGE)
    flow(fig, px, py + ph - 0.045, t["flow1"], PEACH, ROSE)
    flow(fig, px, py + ph - 0.110, t["flow2"], "#fbe3d2", ORANGE)
    tile_w = pw / 3
    pct, n, total = stats["in_vivo_pct"], stats["in_vivo"], stats["autoimmune_total"]
    for i, (big, colour, name, detail) in enumerate(t["tiles2"]):
        cx = px + tile_w * (i + 0.5)
        fig.text(cx, py + 0.082, big.format(pct=pct), ha="center", va="center",
                 fontsize=z["big2"], fontweight="bold", color=colour, zorder=4)
        fig.text(cx, py + 0.046, name, ha="center", va="center",
                 fontsize=z["name"] - 0.4, fontweight="bold", color=INK, zorder=4)
        fig.text(cx, py + 0.016, detail.format(pct=pct, n=n, total=total),
                 ha="center", va="center", fontsize=z["detail"] - 0.6,
                 color=BODY, zorder=4)

    # ③ conditions under study next
    px, py, pw, ph = panel(fig, 0.040, 0.200, 0.920, 0.165, "③", t["p3"], ROSE)
    cw, ch = 0.280, 0.034
    top = py + ph - 0.020
    for i, label in enumerate(t["chips"]):
        col, row = i % 3, i // 3
        x = px + 0.016 + col * (cw + 0.020)
        y = top - ch - row * (ch + 0.012)
        rounded(fig, x, y, cw, ch, CHIP_FILL, edge=PEACH, lw=1.0, z=3)
        fig.text(x + 0.014, y + ch / 2, label, ha="left", va="center",
                 fontsize=z["chip"], color=INK, zorder=4)

    caution(fig, t["caution"], z["caution"])
    sep = ", " if EN else "，"
    footer(fig, EN, t["source"] + sep + data_month_str(EN), t["next"], z["source"])
    save(fig, "post04_infographic", EN)


def main():
    stats = count_in_vivo()
    print(json.dumps({k: v for k, v in stats.items() if k != "method"},
                     ensure_ascii=False))
    for lang in ("zh", "en"):
        build04(lang, stats)


if __name__ == "__main__":
    main()
