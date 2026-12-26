#!/usr/bin/env python3
"""Pure-Python stdlib PDF 1.4 generator for the 2-Page Tomato Ads Executive Readout & CFO Memo.

Outputs: report/Tomato_Ads_Executive_Readout.pdf (strictly 2 A4 pages: 595 x 842 pt)
Zero external dependencies; uses core PDF Type1 Helvetica / Helvetica-Bold fonts (WinAnsi ASCII-safe).
"""

from __future__ import annotations

from pathlib import Path

OUT_PDF = Path(__file__).resolve().parent / "Tomato_Ads_Executive_Readout.pdf"
PAGE_W, PAGE_H = 595, 842  # A4 in points


def esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class PageCanvas:
    def __init__(self) -> None:
        self.ops: list[str] = []

    def rect(self, x: float, y_top: float, w: float, h: float, fill: tuple | None = None, stroke: tuple | None = None, lw: float = 0.7) -> None:
        y = PAGE_H - y_top - h
        if fill:
            self.ops.append(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg")
        if stroke:
            self.ops.append(f"{stroke[0]:.3f} {stroke[1]:.3f} {stroke[2]:.3f} RG {lw:.2f} w")
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        self.ops.append(f"{x:.1f} {y:.1f} {w:.1f} {h:.1f} re {op}")

    def line(self, x1: float, y1_top: float, x2: float, y2_top: float, color: tuple = (0.7, 0.75, 0.82), lw: float = 0.6, dash: str = "") -> None:
        self.ops.append(f"q {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG {lw:.2f} w")
        if dash:
            self.ops.append(f"[{dash}] 0 d")
        self.ops.append(f"{x1:.1f} {PAGE_H - y1_top:.1f} m {x2:.1f} {PAGE_H - y2_top:.1f} l S Q")

    def text(self, x: float, y_top: float, s: str, size: float = 8.5, bold: bool = False, color: tuple = (0.06, 0.09, 0.16), align: str = "left") -> None:
        font = "/F2" if bold else "/F1"
        tx = x
        if align == "right":
            tx = x - len(s) * size * 0.50
        elif align == "center":
            tx = x - len(s) * size * 0.25
        y = PAGE_H - y_top - size
        self.ops.append(f"BT {font} {size:.1f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg {tx:.1f} {y:.1f} Td ({esc(s)}) Tj ET")

    def wrapped(self, x: float, y_top: float, s: str, max_chars: int, size: float = 8.0, line_h: float = 11.2, bold: bool = False, color: tuple = (0.12, 0.16, 0.23)) -> float:
        words = s.split()
        lines, cur = [], ""
        for w in words:
            if len(cur) + len(w) + (1 if cur else 0) <= max_chars:
                cur = (cur + " " + w).strip()
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        y = y_top
        for ln in lines:
            self.text(x, y, ln, size=size, bold=bold, color=color)
            y += line_h
        return y

    def stream(self) -> bytes:
        return ("\n".join(self.ops) + "\n").encode("latin-1", errors="replace")


def build_page1() -> PageCanvas:
    p = PageCanvas()
    RED = (0.86, 0.15, 0.15)
    DARK = (0.06, 0.09, 0.16)
    MUTED = (0.35, 0.42, 0.50)
    SLATE = (0.94, 0.96, 0.98)
    BORDER = (0.78, 0.83, 0.89)

    # Header
    p.text(36, 30, "CONFIDENTIAL  |  EXECUTIVE DECISION MEMORANDUM", size=7.2, bold=True, color=RED)
    p.text(36, 42, "CFO Memo: Boost Ads Incrementality Audit", size=16.5, bold=True, color=DARK)
    p.text(559, 36, "India AI Open  |  Round 2", size=7.8, bold=True, color=MUTED, align="right")
    p.text(559, 48, "Data Analyst (Gen AI) - Scale", size=7.4, color=MUTED, align="right")
    p.line(36, 68, 559, 68, color=RED, lw=2.0)

    # Meta strip
    p.rect(36, 76, 523, 30, fill=SLATE, stroke=BORDER)
    meta = [("TO", "CFO, VP Ads & VP Eng"), ("FROM", "Debasish, Data Analytics"), ("DATE", "December 2026"), ("DATA WINDOW", "Apr 6 - Oct 4, 2026 (IST)")]
    for i, (k, v) in enumerate(meta):
        mx = 46 + i * 130
        p.text(mx, 81, k, size=6.2, bold=True, color=MUTED)
        p.text(mx, 91, v, size=7.8, bold=True, color=DARK)

    # Executive verdict callout
    p.rect(36, 116, 523, 62, fill=(0.996, 0.949, 0.949), stroke=(0.98, 0.65, 0.65))
    p.rect(36, 116, 4, 62, fill=RED)
    p.text(48, 123, "EXECUTIVE VERDICT", size=7.2, bold=True, color=(0.60, 0.11, 0.11))
    p.wrapped(
        48, 134,
        "Boost is NOT a 3x incremental growth engine. Sales's 3.1243x figure measures 24-hour last-touch attributed GMV "
        "(Rs. 24.29M / Rs. 7.77M). Across 4 clean staggered-rollout causal estimators, true incremental ROAS (iROAS) is "
        "0.31x-0.69x -- meaning 78%-87% of attributed orders were organic. Do NOT kill Boost (zero cannibalization of "
        "non-adopters, p = 0.44); reprice CPCs, retarget discovery segments, cap over-billing, and guard payment releases.",
        max_chars=96, size=8.0, line_h=10.8, color=DARK,
    )

    # 4 KPI cards
    kpis = [
        ("SALES 24H ROAS", "3.12x", "Rs. 24.29M attr (not causal)", SLATE, BORDER, DARK),
        ("CLEAN CAUSAL iROAS", "0.40-0.69x", "TWFE 0.693x [0.53, 0.86]", (0.996, 0.949, 0.949), (0.98, 0.65, 0.65), (0.72, 0.11, 0.11)),
        ("EARLY CHURN RATE", "18.7%", "77 / 411 stopped pre-Oct 4", (0.996, 0.949, 0.949), (0.98, 0.65, 0.65), (0.72, 0.11, 0.11)),
        ("OVER-BILLED >105% CAP", "Rs. 66,763", "1,084 days | max 1.81x", (0.996, 0.949, 0.949), (0.98, 0.65, 0.65), (0.72, 0.11, 0.11)),
    ]
    for i, (lbl, val, sub, fl, st, vc) in enumerate(kpis):
        kx = 36 + i * 133
        p.rect(kx, 188, 124, 48, fill=fl, stroke=st)
        p.text(kx + 8, 195, lbl, size=6.2, bold=True, color=MUTED)
        p.text(kx + 8, 206, val, size=12.5, bold=True, color=vc)
        p.text(kx + 8, 223, sub, size=6.4, color=MUTED)

    # Section 1: Truth Table
    p.text(36, 250, "1. ROAS TRUTH TABLE -- NAIVE METRICS VS. CLEAN CAUSAL ESTIMATORS", size=9.2, bold=True, color=DARK)
    p.line(36, 263, 559, 263, color=BORDER)
    cols_x = [40, 232, 344, 412, 474]
    p.rect(36, 267, 523, 18, fill=SLATE)
    for cx, h in zip(cols_x, ["Estimator / Specification", "Validity", "Inc. GMV", "Spend", "ROAS (95% CI)"]):
        p.text(cx, 272, h, size=6.9, bold=True, color=MUTED)

    rows = [
        ("Sales Last-Touch 24h (Descriptive)", "Not causal (organic)", "Rs. 24.29M", "Rs. 7.77M", "3.124x", False),
        ("Naive W2 DiD vs Never-Adopters*", "FAILS PT (p=0.00033)", "Rs. 3.53M", "Rs. 2.88M", "1.224x [0.96,1.49]", False),
        ("1. W1 vs Not-Yet-Treated W2 (Wk9-16)", "CLEAN (PT p=0.656)", "Rs. 0.77M", "Rs. 1.91M", "0.402x [0.10,0.71]", True),
        ("2. Reverse DiD: W2 Act vs W1 Act", "CLEAN (adopters only)", "Rs. 1.27M", "Rs. 2.36M", "0.536x [0.22,0.85]", True),
        ("3. Pooled Adopters TWFE (411x26)", "CLEAN (headline)", "Rs. 5.39M", "Rs. 7.77M", "0.693x [0.53,0.86]", True),
        ("4. City Market ITT (All W1 vs W2)", "CLEAN (PT p=0.743)", "Rs. 0.92M", "Rs. 1.91M", "0.484x [0.01,0.96]", True),
        ("5. Cannibalization (W1 vs W2 NA)", "CLEAN (no spillover)", "+Rs. 0.26M", "Rs. 0", "p=0.44 (no loss)", False),
    ]
    ry = 285
    for idx, (e, v, g, sp, r, hi) in enumerate(rows):
        if hi:
            p.rect(36, ry, 523, 18, fill=(0.996, 0.957, 0.957))
        elif idx == 6:
            p.rect(36, ry, 523, 18, fill=(0.94, 0.992, 0.956))
        p.text(cols_x[0], ry + 5, e, size=7.1, bold=hi, color=DARK)
        p.text(cols_x[1], ry + 5, v, size=6.9, color=MUTED)
        p.text(cols_x[2], ry + 5, g, size=7.1, color=DARK)
        p.text(cols_x[3], ry + 5, sp, size=7.1, color=DARK)
        p.text(cols_x[4], ry + 5, r, size=7.0, bold=hi or idx == 0, color=(0.72, 0.11, 0.11) if hi else DARK)
        p.line(36, ry + 18, 559, ry + 18, color=(0.90, 0.92, 0.95), lw=0.4)
        ry += 18

    # Section 2: Financial & Billing Risk
    p.text(36, 424, "2. FINANCIAL, ADVERTISER-CHURN & DATA INTEGRITY EXPOSURE", size=9.2, bold=True, color=DARK)
    p.line(36, 437, 559, 437, color=BORDER)
    p.rect(36, 443, 255, 84, fill=SLATE, stroke=BORDER)
    p.text(46, 450, "Advertiser Churn & Renewal Risk", size=7.8, bold=True, color=DARK)
    p.wrapped(
        46, 463,
        "On Rs. 7.77M ad spend, Boost generated Rs. 3.1M-5.4M incremental GMV (well below 1.0x GMV breakeven, worse on "
        "gross margin). 77 of 411 partners (18.7%) already halted campaigns before Oct 4. Selling Boost as '3x ROAS' "
        "creates major Wave 2 renewal and trust risk.",
        max_chars=48, size=7.4, line_h=10.2,
    )
    p.rect(304, 443, 255, 84, fill=SLATE, stroke=BORDER)
    p.text(314, 450, "9 Planted Production Anomalies Audited", size=7.8, bold=True, color=DARK)
    p.wrapped(
        314, 463,
        "1,084 campaign-days billed >105% of daily cap (Rs. 66,763 excess; max CMP0132 1.81x). 368 pre-start clicks "
        "(Rs. 3,561). 17,518 off-hours clicks (00-07h) show 99.94% 72h conv vs 4.56% daytime. 1,200 dup orders, 369 city "
        "aliases & 397 blank customer_ids cleaned in staging.",
        max_chars=48, size=7.4, line_h=10.2,
    )

    # Section 3: Week-21 Outage
    p.text(36, 540, "3. WEEK-21 KOLKATA DIP -- ENGINEERING BUG, NOT RAIN", size=9.2, bold=True, color=DARK)
    p.line(36, 553, 559, 553, color=BORDER)
    p.wrapped(
        36, 560,
        "Kolkata GMV fell -Rs. 396,176 (-20.91%) from Wk 20 (Rs. 1,895,020) to Wk 21 (Rs. 1,498,844). Log-additive GMV "
        "decomposition proves 85.95% (-Rs. 340,525) came from order completion rate (94.92% -> 77.59%). Android release "
        "7.4.0 (Kolkata only, Aug 24-29) spiked UPI payment_failed to 64.47% (606/940) vs 1.24% on 7.3.5 and 1.92% on "
        "hotfix 7.4.1 (Aug 30). Direct loss: Rs. 326,960-Rs. 338,577 (~575 orders). Rain (240.7mm) is a red herring: "
        "across 9 cities rain INCREASES orders (+0.47 ord/mm, p = 0.0032). All-India GMV appeared up (+Rs. 114,736 / +0.67%) "
        "only because Raksha Bandhan (Aug 28) lifted 5 other cities (+Rs. 612,367).",
        max_chars=102, size=7.8, line_h=11.0,
    )

    # Section 4: Q1-Q15 strip
    p.text(36, 650, "4. VERIFIED 15 BUSINESS QUESTIONS SUMMARY (RECONCILED TO SQL)", size=9.2, bold=True, color=DARK)
    p.line(36, 663, 559, 663, color=BORDER)
    p.rect(36, 669, 523, 86, fill=SLATE, stroke=BORDER)
    q_lines = [
        "Q1 Total GMV (deliv items): Rs. 440,228,493   |   Q2 Restaurants ran Boost: 411   |   Q3 CTR: 2.2937% served / 3.5242% view",
        "Q4 Click->Order (24h deliv): 5.2484%   |   Q5 Total Ad Spend: Rs. 7,774,394.02 (avg CPC Rs. 9.66)   |   Q6 Sales ROAS: 3.1243x",
        "Q7 Highest CTR city: Ahmedabad (3.3280%)   |   Q8 Best conv cuisine: Pizza (5.9735%)   |   Q9 Post-launch AOV diff: -Rs. 0.36*",
        "Q10 Kolkata lowest wk: Wk 21 (-Rs. 396,176 / -20.91%)   |   Q11 Cancelled: 3.95%  |  Payment failed: 1.59%",
        "Q12 Top spender: RCHE093 (Rs. 40,783.67)   |   Q13 Top 10% share: 18.83% (top 41; 19.26% top 42)",
        "Q14 All-India Wk21 vs 20: +Rs. 114,736 (+0.67%; ISO: -0.71%)   |   Q15 Distinct click+order cust (24h deliv): 34,483",
    ]
    for i, ql in enumerate(q_lines):
        p.text(46, 677 + i * 12.2, ql, size=6.85, color=DARK)

    # Footer
    p.line(36, 796, 559, 796, color=BORDER, lw=0.5)
    p.text(36, 803, "Tomato Ads Analytics  |  Page 1 of 2 -- Standalone CFO Memo", size=7.0, color=MUTED)
    p.text(559, 803, "87/87 Data Tests PASS  |  15/15 SQL Parity PASS", size=7.0, color=MUTED, align="right")
    return p


def build_page2() -> PageCanvas:
    p = PageCanvas()
    RED = (0.86, 0.15, 0.15)
    GREEN = (0.09, 0.64, 0.29)
    BLUE = (0.01, 0.52, 0.78)
    AMBER = (0.92, 0.58, 0.05)
    PURPLE = (0.55, 0.36, 0.88)
    DARK = (0.06, 0.09, 0.16)
    MUTED = (0.35, 0.42, 0.50)
    SLATE = (0.94, 0.96, 0.98)
    BORDER = (0.78, 0.83, 0.89)

    # Header
    p.text(36, 30, "EVIDENCE & OPERATIONAL ROADMAP", size=7.2, bold=True, color=RED)
    p.text(36, 42, "Pricing, Targeting & Engineering Action Plan", size=16.5, bold=True, color=DARK)
    p.text(559, 36, "Staggered DiD + Bonus Models", size=7.8, bold=True, color=MUTED, align="right")
    p.text(559, 48, "Tomato Ads Scale Submission", size=7.4, color=MUTED, align="right")
    p.line(36, 68, 559, 68, color=RED, lw=2.0)

    # Two side-by-side vector charts
    # Chart 1: ROAS Reality Check
    p.rect(36, 78, 255, 148, fill=(1, 1, 1), stroke=BORDER)
    p.text(46, 85, "Chart 1: Sales ROAS vs. Clean Causal iROAS", size=7.8, bold=True, color=DARK)
    base_y = 200
    p.line(54, base_y, 280, base_y, color=MUTED, lw=0.7)
    # 1.0x line (max 3.4x -> scale 27 px per 1.0x)
    y_1x = base_y - 27
    p.line(54, y_1x, 280, y_1x, color=AMBER, lw=0.9, dash="3 2")
    p.text(279, y_1x - 8, "1.0x breakeven", size=5.8, bold=True, color=(0.72, 0.42, 0.02), align="right")
    bars1 = [("Sales 24h", 3.12, AMBER), ("Naive*", 1.22, PURPLE), ("TWFE", 0.69, RED), ("Mkt ITT", 0.48, RED), ("W1vW2", 0.40, RED)]
    for i, (lbl, val, col) in enumerate(bars1):
        bx = 62 + i * 44
        bh = val * 27
        p.rect(bx, base_y - bh, 26, bh, fill=col)
        p.text(bx + 13, base_y - bh - 9, f"{val:.2f}x", size=6.2, bold=True, color=DARK, align="center")
        p.text(bx + 13, base_y + 4, lbl, size=6.0, color=MUTED, align="center")

    # Chart 2: Cuisine iROAS Paradox
    p.rect(304, 78, 255, 148, fill=(1, 1, 1), stroke=BORDER)
    p.text(314, 85, "Chart 2: Cuisine iROAS (Conversion != Lift!)", size=7.8, bold=True, color=DARK)
    y0 = 186
    p.line(316, y0, 548, y0, color=MUTED, lw=0.7)
    bars2 = [("Hlth", 0.88, GREEN), ("Chin", 0.81, GREEN), ("Biry", 0.75, GREEN), ("Dess", 0.51, BLUE), ("NInd", 0.30, BLUE), ("SInd", 0.23, BLUE), ("Pizza", -0.01, RED), ("Strt", -0.05, RED)]
    for i, (lbl, val, col) in enumerate(bars2):
        bx = 320 + i * 28
        bh = abs(val) * 82
        if val >= 0:
            p.rect(bx, y0 - bh, 19, bh, fill=col)
            p.text(bx + 9.5, y0 - bh - 8, f"{val:.2f}", size=5.4, bold=True, color=DARK, align="center")
            p.text(bx + 9.5, y0 + 4, lbl, size=5.6, color=MUTED, align="center")
        else:
            p.rect(bx, y0, 19, max(3, bh), fill=col)
            p.text(bx + 9.5, y0 + max(3, bh) + 3, f"{val:.2f}", size=5.4, bold=True, color=RED, align="center")
            p.text(bx + 9.5, y0 - 8, lbl, size=5.6, color=MUTED, align="center")

    # Chart 3: Kolkata Daily Pay Fail % full width
    p.rect(36, 236, 523, 112, fill=(1, 1, 1), stroke=BORDER)
    p.text(46, 243, "Chart 3: Kolkata Daily Payment Failure Rate (Aug 21 - Sep 1, 2026) -- Android 7.4.0 Outage & 7.4.1 Hotfix", size=7.8, bold=True, color=DARK)
    kol_pts = [
        ("8/21", 1.39), ("8/22", 1.11), ("8/23", 0.98),
        ("8/24", 9.52), ("8/25", 23.80), ("8/26", 23.24),
        ("8/27", 25.41), ("8/28", 23.70), ("8/29", 25.47),
        ("8/30", 1.54), ("8/31", 1.17), ("9/1", 1.65),
    ]
    kbase = 324
    p.line(58, kbase, 540, kbase, color=MUTED, lw=0.6)
    p.line(58, kbase - 60, 540, kbase - 60, color=(0.90, 0.92, 0.95), lw=0.5)
    p.text(54, kbase - 63, "28%", size=5.8, color=MUTED, align="right")
    p.text(54, kbase - 3, "0%", size=5.8, color=MUTED, align="right")
    for i, (dl, pct) in enumerate(kol_pts):
        bx = 66 + i * 40
        bh = pct / 28.0 * 60.0
        col = RED if pct > 5 else GREEN
        p.rect(bx, kbase - bh, 22, max(2, bh), fill=col)
        p.text(bx + 11, kbase - bh - 8, f"{pct:.1f}%", size=5.4, bold=pct > 5, color=RED if pct > 5 else DARK, align="center")
        p.text(bx + 11, kbase + 4, dl, size=5.7, color=MUTED, align="center")
    p.text(286, 255, "Android 7.4.0 live (Aug 24-29: UPI 64.47% fail)", size=6.2, bold=True, color=RED, align="center")
    p.text(448, 286, "7.4.1 fix Aug 30", size=6.0, bold=True, color=GREEN, align="center")

    # Section 5: 4 Recommendations
    p.text(36, 364, "5. FOUR QUANTIFIED PRICING, TARGETING & ENGINEERING RECOMMENDATIONS", size=9.2, bold=True, color=DARK)
    p.line(36, 377, 559, 377, color=BORDER)
    recs = [
        ("1. Reprice Boost CPC (Rs. 9.66 -> Rs. 4.50-5.50)",
         "Lower average CPC or introduce Pay-per-New-Customer pricing (floor bids for returning buyers who already convert organically at 6.87%).",
         "At Rs. 4.80 CPC, TWFE iROAS flips 0.69x -> 1.39x GMV (+100% ROI), curbing 18.7% early churn."),
        ("2. Retarget Discovery Cohorts",
         "Shift sales & credits AWAY from 4.2+ rating (0.26x), visibility (0.33x), Pizza (-0.01x), and Street Food (-0.05x) TOWARD [3.8,4.2) rating (0.62x), orders (0.43x), Healthy/Chinese/Biryani (0.75-0.88x) and Rs. 800/day tier (0.88x).",
         "Bonus Budget Optimiser (+-50% cap) lifts incremental GMV +Rs. 61,585 (+2.03%) on fixed spend."),
        ("3. Fix Billing Caps & Dual Reporting",
         "Enforce hard server-side pacing caps (<=102%), issue Rs. 66,763 goodwill credit for >105% overages, ship dual Attributed + Incremental metrics in Partner Portal, and audit 17,518 off-hours clicks (00-07h).",
         "Eliminates 1,084 over-billing events and restores trust before Wave 2 renewals."),
        ("4. Payment Canary & P0 Rollback Guardrails",
         "Mandate staged 1% -> 10% -> 100% cross-city canary rollouts with automated P0 auto-rollback when any app_version x payment_method exceeds 15% failure rate (n >= 50).",
         "Prevents Rs. 327K-396K/wk outages; fires on Aug 24 (5 days early, 0 false alarms)."),
    ]
    ry = 384
    for title, body, impact in recs:
        p.rect(36, ry, 523, 52, fill=SLATE, stroke=BORDER)
        p.rect(36, ry, 3.5, 52, fill=BLUE)
        p.text(46, ry + 6, title, size=8.0, bold=True, color=DARK)
        y_next = p.wrapped(46, ry + 18, body, max_chars=99, size=7.1, line_h=9.6, color=DARK)
        p.text(46, max(y_next + 1, ry + 39), f"Impact: {impact}", size=7.0, bold=True, color=(0.06, 0.45, 0.22))
        ry += 59

    # Section 6: Heterogeneity table
    p.text(36, 628, "6. SEGMENT HETEROGENEITY SNAPSHOT (W1 VS. NOT-YET-TREATED W2, WK 9-16)", size=9.2, bold=True, color=DARK)
    p.line(36, 641, 559, 641, color=BORDER)
    hcols = [40, 130, 260, 355, 470]
    p.rect(36, 645, 523, 17, fill=SLATE)
    for cx, h in zip(hcols, ["Dimension", "Top Segment", "iROAS (95% CI)", "Weakest Segment", "iROAS (95% CI)"]):
        p.text(cx, 650, h, size=6.8, bold=True, color=MUTED)
    hrows = [
        ("Objective", "orders (n=139/178)", "0.43x [0.08, 0.78]", "visibility (n=34/60)", "0.33x [-0.30, 0.97]"),
        ("Rating Tier", "[3.8, 4.2) (n=66/81)", "0.62x [0.16, 1.08]", "[4.2, 5.0] (n=97/139)", "0.26x [-0.17, 0.68]"),
        ("Daily Budget", "Rs. 800/day (n=34/60)", "0.88x [0.16, 1.60]", "Rs. 300/day (n=36/49)", "0.15x [-0.64, 0.93]"),
        ("Wave 1 City", "Bengaluru (n=42/238)", "0.56x [0.09, 1.03]", "Hyderabad (n=44/238)", "0.25x [-0.22, 0.71]"),
    ]
    hy = 662
    for d, ts, ti, ws, wi in hrows:
        p.text(hcols[0], hy + 4, d, size=7.0, bold=True, color=DARK)
        p.text(hcols[1], hy + 4, ts, size=6.9, color=DARK)
        p.text(hcols[2], hy + 4, ti, size=6.9, bold=True, color=GREEN)
        p.text(hcols[3], hy + 4, ws, size=6.9, color=DARK)
        p.text(hcols[4], hy + 4, wi, size=6.9, color=RED)
        p.line(36, hy + 16, 559, hy + 16, color=(0.90, 0.92, 0.95), lw=0.4)
        hy += 16

    # Verification & Bonus footer card
    p.rect(36, 736, 523, 46, fill=(0.94, 0.992, 0.956), stroke=(0.53, 0.94, 0.67))
    p.text(46, 743, "BONUS FORECAST & PRODUCTION VERIFICATION SUMMARY", size=7.2, bold=True, color=(0.08, 0.42, 0.20))
    p.wrapped(
        46, 755,
        "6-Week GMV Forecast (Wk 27-32, Kol Wk 21 imputed): 1.37% backtest MAPE on Wk 22-26 with 80%/95% CIs.  "
        "Engineering QA: 87/87 Data Tests PASS | 15/15 SQL Parity PASS | 20/20 AI Eval + 10/10 Stress + 5/5 C-Authorizer Blocks | 90-Day Plan: 10% geo-holdout + Rs. 4.80 CPC A/B test.",
        max_chars=104, size=6.85, line_h=9.6, color=DARK,
    )

    p.line(36, 796, 559, 796, color=BORDER, lw=0.5)
    p.text(36, 803, "Tomato Ads Analytics  |  Page 2 of 2 -- Evidence, Recommendations & Roadmap", size=7.0, color=MUTED)
    p.text(559, 803, "Live Dashboard + POST /api/ask  |  Reproducible Repo", size=7.0, color=MUTED, align="right")
    return p


def write_pdf(pages: list[PageCanvas], out_path: Path) -> None:
    objs: list[bytes] = []

    def add_obj(data: bytes) -> int:
        objs.append(data)
        return len(objs)

    # 1: Catalog, 2: Pages (placeholder), 3: F1 Helvetica, 4: F2 Helvetica-Bold
    add_obj(b"<< /Type /Catalog /Pages 2 0 R >>")
    add_obj(b"")  # placeholder for Pages
    add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    page_refs = []
    for pc in pages:
        stream = pc.stream()
        s_id = add_obj(f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"endstream")
        p_id = add_obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {s_id} 0 R >>".encode("ascii")
        )
        page_refs.append(f"{p_id} 0 R")

    objs[1] = f"<< /Type /Pages /Kids [{' '.join(page_refs)}] /Count {len(pages)} >>".encode("ascii")

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for i, data in enumerate(objs, start=1):
        offsets.append(len(buf))
        buf.extend(f"{i} 0 obj\n".encode("ascii"))
        buf.extend(data)
        buf.extend(b"\nendobj\n")

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(buf))

    # Self-verify
    raw = out_path.read_bytes()
    assert raw.startswith(b"%PDF-1.4"), "Missing %PDF-1.4 header"
    assert b"/Count 2" in raw, "PDF page count must be exactly 2"
    assert raw.rstrip().endswith(b"%%EOF"), "Missing %%EOF trailer"
    print(f"PDF GENERATED & VERIFIED: {out_path} ({len(raw):,} bytes, strictly 2 A4 pages)")


def main() -> None:
    write_pdf([build_page1(), build_page2()], OUT_PDF)


if __name__ == "__main__":
    main()
