from __future__ import annotations

from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Portfolio_Risk_Memo.pdf"
NAVY = colors.HexColor("#0B1F33")
BLUE = colors.HexColor("#1261A0")
TEAL = colors.HexColor("#00A6A6")
RED = colors.HexColor("#D1495B")
GOLD = colors.HexColor("#E3B341")
LIGHT = colors.HexColor("#EAF0F6")
PALE = colors.HexColor("#F7F9FC")
GRAY = colors.HexColor("#667085")


metrics = pd.read_csv(ROOT / "outputs" / "risk_metrics.csv", index_col=0)
risk = pd.read_csv(ROOT / "outputs" / "risk_contributions.csv", index_col=0)
stress = pd.read_csv(ROOT / "outputs" / "stress_test_results.csv")
mc = pd.read_csv(ROOT / "outputs" / "monte_carlo_summary.csv")
summary = dict(pd.read_csv(ROOT / "outputs" / "portfolio_summary.csv").values)


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="MemoTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=19, leading=22, textColor=colors.white, spaceAfter=4))
styles.add(ParagraphStyle(name="MemoSub", parent=styles["Normal"], fontName="Helvetica", fontSize=8.2, leading=10, textColor=colors.HexColor("#DDE7F1")))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=11.5, leading=14, textColor=NAVY, spaceBefore=5, spaceAfter=5))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11.2, textColor=colors.HexColor("#1F2937"), spaceAfter=4))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.8, leading=8.6, textColor=GRAY))
styles.add(ParagraphStyle(name="Callout", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=10.2, leading=13, textColor=NAVY, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="Kpi", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=15, leading=17, textColor=NAVY, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="KpiLabel", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=6.8, leading=8, textColor=GRAY, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="Foot", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.2, leading=7.5, textColor=GRAY))


def P(text: str, style: str = "Bodyx") -> Paragraph:
    return Paragraph(text, styles[style])


def pct(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}%}"


def money(x: float) -> str:
    return f"${x:,.0f}"


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 17 * mm, w, 17 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.drawString(16 * mm, h - 10.5 * mm, "THOMASRBUILDS | PUBLIC RISK RESEARCH")
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawString(16 * mm, 9 * mm, "Data through 31 Dec 2025 | Built 11 Jul 2026 | Illustrative public portfolio | Not investment advice")
    canvas.drawRightString(w - 16 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def table(data, widths, header=True, font=7.1, row_bg=None):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font),
        ("LEADING", (0, 0), (-1, -1), font + 2),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCD6E0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    for i in range(1 if header else 0, len(data)):
        if i % 2 == 0:
            commands.append(("BACKGROUND", (0, i), (-1, i), PALE))
    if row_bg:
        for r, c in row_bg.items():
            commands.append(("BACKGROUND", (0, r), (-1, r), c))
    t.setStyle(TableStyle(commands))
    return t


doc = SimpleDocTemplate(
    str(OUT),
    pagesize=A4,
    rightMargin=16 * mm,
    leftMargin=16 * mm,
    topMargin=22 * mm,
    bottomMargin=15 * mm,
    title="Portfolio Risk and Stress-Testing Memo",
    author="Thomas Rule",
)

story = []

# Page 1
title_band = Table(
    [[P("PORTFOLIO RISK & STRESS-TESTING ENGINE", "MemoTitle"), P("PUBLIC RISK MEMO", "MemoSub")],
     [P("When diversification by ticker is not diversification by economic exposure", "MemoSub"), P("31 DEC 2025", "MemoSub")]],
    colWidths=[137 * mm, 25 * mm],
)
title_band.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (1, -1), "RIGHT"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
story += [title_band, Spacer(1, 4 * mm)]

story.append(P("Executive conclusion", "H1x"))
story.append(Table([[P(
    f"The portfolio holds seven tickers, but its risk is not evenly distributed. Bitcoin and MSTR are only <b>{pct(summary['BTC + MSTR weight'])}</b> of capital yet contribute <b>{pct(summary['BTC + MSTR share of volatility'])}</b> of modelled volatility. MSTR is a separate listed security, but its Bitcoin treasury strategy makes it a leveraged, equity-wrapped extension of the same dominant risk factor. In a panic, ticker count is therefore a weak defence.",
    "Callout")]], colWidths=[162 * mm], style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF2CC")), ("BOX", (0, 0), (-1, -1), 1, GOLD), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)])))
story.append(Spacer(1, 3 * mm))

portfolio_metrics = metrics.loc["Portfolio"]
kpi_data = [[P("ANNUALISED RETURN", "KpiLabel"), P("ANNUALISED VOL", "KpiLabel"), P("MAX DRAWDOWN", "KpiLabel"), P("HISTORICAL VAR", "KpiLabel"), P("EXPECTED SHORTFALL", "KpiLabel")],
            [P(pct(portfolio_metrics["CAGR"]), "Kpi"), P(pct(portfolio_metrics["Annualised Volatility"]), "Kpi"), P(pct(portfolio_metrics["Maximum Drawdown"]), "Kpi"), P(pct(portfolio_metrics["Historical VaR (95%)"]), "Kpi"), P(pct(portfolio_metrics["CVaR / Expected Shortfall (95%)"]), "Kpi")]]
kpis = Table(kpi_data, colWidths=[32.4 * mm] * 5)
kpis.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE), ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#C8D3DF")), ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#DDE5ED")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
story += [kpis, Spacer(1, 3 * mm)]

story.append(P("Public example portfolio and risk decomposition", "H1x"))
risk_rows = [["Asset", "Weight", "Ann. vol", "Share of portfolio vol", "Risk reading"]]
readings = {"BTC":"Direct crypto risk", "MSTR":"BTC + equity + leverage + premium", "SPY":"Broad equity benchmark", "QQQ":"Growth / duration equity", "GLD":"Real-asset diversifier", "IEF":"Rate-duration exposure", "CASH":"T-bill proxy"}
for asset in ["BTC", "MSTR", "SPY", "QQQ", "GLD", "IEF", "CASH"]:
    risk_rows.append([asset, pct(risk.loc[asset, "Weight"]), pct(metrics.loc[asset, "Annualised Volatility"]), pct(risk.loc[asset, "% of Portfolio Volatility"]), readings[asset]])
story.append(table(risk_rows, [20*mm, 20*mm, 23*mm, 34*mm, 65*mm], font=6.9, row_bg={1:colors.HexColor("#FFF7E6"),2:colors.HexColor("#FFF7E6")}))
story.append(Spacer(1, 2.5 * mm))

two_col = Table([
    [[P("Why MSTR is not new diversification", "H1x"), P("MSTR's sample beta to SPY is 3.40, annualised volatility is 108.9%, and maximum drawdown is 81.1%. Its return stream includes Bitcoin sensitivity plus corporate, financing, dilution and NAV-premium risk. Those extra risks can make MSTR fall more than Bitcoin; they do not make the position independent of Bitcoin.")],
     [P("What normal correlations miss", "H1x"), P("The observed BTC-MSTR correlation is high, but a single correlation coefficient is still an average across regimes. Liquidity shocks can push risky assets toward one common factor while defensive assets fail. The stress engine therefore sits beside - not beneath - the correlation matrix.")]]
], colWidths=[79*mm, 79*mm])
two_col.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)]))
story.append(two_col)
story.append(Spacer(1, 2 * mm))
story.append(P("Historical portfolio drawdown", "H1x"))
dd_image = Image(str(ROOT / "outputs" / "drawdown.png"), width=150 * mm, height=55 * mm)
dd_image.hAlign = "CENTER"
story.append(dd_image)
story.append(Spacer(1, 1.5 * mm))
story.append(P("Model scope: month-end adjusted prices from Dec 2020 to Dec 2025; 60 return observations; SPY benchmark; BIL as cash proxy. Portfolio weights and stress shocks are illustrative assumptions. Outputs are historical or model-derived, not forecasts.", "Foot"))

story.append(PageBreak())

# Page 2
page2_band = Table([[P("STRESS TESTS, TAIL RISK & IMPLEMENTATION", "MemoTitle"), P("PAGE 2", "MemoSub")]], colWidths=[137 * mm, 25 * mm])
page2_band.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("ALIGN", (1, 0), (1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
story += [page2_band, Spacer(1, 2 * mm)]
story.append(P("Stress outcomes", "H1x"))
selected = [
    "2008-style equity crash", "March 2020 liquidity shock", "2022 inflation and rate shock", "Bitcoin falls 60%",
    "MSTR falls substantially more than Bitcoin", "MSTR NAV premium collapses", "Bitcoin rises while MSTR underperforms",
    "Gold rallies while equities fall", "Bonds and equities fall together", "All risky assets correlate in a panic",
]
stress_rows = [["Scenario", "Portfolio impact", "End value", "Classification"]]
classifications = {
    "2008-style equity crash":"Historical-style analogue", "March 2020 liquidity shock":"Historical-style analogue",
    "2022 inflation and rate shock":"Historically anchored", "Bitcoin falls 60%":"Illustrative",
    "MSTR falls substantially more than Bitcoin":"Illustrative", "MSTR NAV premium collapses":"Illustrative single-factor",
    "Bitcoin rises while MSTR underperforms":"Illustrative upside divergence", "Gold rallies while equities fall":"Illustrative",
    "Bonds and equities fall together":"Illustrative", "All risky assets correlate in a panic":"Illustrative correlation break",
}
for name in selected:
    r = stress.loc[stress["Scenario"] == name].iloc[0]
    stress_rows.append([name, pct(r["Portfolio Impact"]), money(100000 * (1 + r["Portfolio Impact"])), classifications[name]])
story.append(table(stress_rows, [72*mm, 27*mm, 25*mm, 38*mm], font=6.6))
story.append(Spacer(1, 2 * mm))
story.append(P("The 2008 and March 2020 rows are historical-style analogues, not literal portfolio replays: today's BTC/MSTR exposure and MSTR capital structure are not directly comparable across those periods. The 2022 vector is historically anchored but simplified. All shock cells are editable in the workbook.", "Smallx"))

story.append(P("Tail-risk measures and Monte Carlo", "H1x"))
var_data = [
    ["Measure", "One-month loss", "Loss on $100k", "What it says"],
    ["Historical VaR (95%)", pct(portfolio_metrics["Historical VaR (95%)"]), money(100000*portfolio_metrics["Historical VaR (95%)"]), "5th percentile of observed returns"],
    ["Parametric VaR (95%)", pct(portfolio_metrics["Parametric VaR (95%)"]), money(100000*portfolio_metrics["Parametric VaR (95%)"]), "Normal mean-vol estimate"],
    ["Expected Shortfall", pct(portfolio_metrics["CVaR / Expected Shortfall (95%)"]), money(100000*portfolio_metrics["CVaR / Expected Shortfall (95%)"]), "Average observed loss beyond VaR"],
]
story.append(table(var_data, [37*mm, 28*mm, 28*mm, 69*mm], font=6.9))
story.append(Spacer(1, 2 * mm))
mc_map = dict(mc.values)
mc_data = [["Monte Carlo (5 years)", "5th percentile", "Median", "95th percentile", "P(end < start)"],
           ["10,000 paths; seed 42", money(mc_map["5th percentile"]), money(mc_map["Median"]), money(mc_map["95th percentile"]), pct(mc_map["Probability below start"])]]
story.append(table(mc_data, [40*mm, 30*mm, 30*mm, 32*mm, 30*mm], font=7.0))
story.append(P("Simulation warning: the model uses correlated normal monthly returns estimated from history. It preserves linear covariance but understates fat tails, skew, liquidity gaps and structural regime change. Strong historical BTC/MSTR returns materially lift the simulated median; that is a model consequence, not a forecast.", "Smallx"))

story.append(P("Risk actions the model supports", "H1x"))
actions = [
    [P("1", "Kpi"), P("Set exposure limits by common risk factor, not only by ticker. Treat BTC + MSTR as one risk cluster for sizing and drawdown governance.")],
    [P("2", "Kpi"), P("Use Expected Shortfall and explicit shock tests beside VaR. VaR is a threshold estimate, not a maximum possible loss.")],
    [P("3", "Kpi"), P("Rebalance against a policy range to control weight drift after a crypto rally. Rebalancing cannot remove shared-factor exposure.")],
    [P("4", "Kpi"), P("Refresh correlations, volatility and beta after a regime break. Do not assume a normal-period matrix survives a panic.")],
]
action_table = Table(actions, colWidths=[12*mm, 150*mm])
action_table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),LIGHT),("BOX",(0,0),(-1,-1),0.4,colors.HexColor("#D4DEE8")),("INNERGRID",(0,0),(-1,-1),0.3,colors.HexColor("#E0E7EF")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
story.append(action_table)
story.append(Spacer(1, 2 * mm))

story.append(P("Sources and limitations", "H1x"))
story.append(P("Price data: Digrin adjusted monthly price pages for BTC-USD, MSTR, SPY, QQQ, GLD, IEF and BIL (accessed 11 Jul 2026). Primary context: U.S. SEC Investor.gov diversification guide; Strategy Inc. FY2025 filing on Bitcoin market-price risk; Federal Reserve/FRED series for S&P 500 and Treasury-rate context. Full URLs and audit notes are in the workbook and METHODOLOGY.md.", "Smallx"))
story.append(P("Limitations: monthly observations miss intramonth losses; adjusted-price quality depends on the source; the five-year sample is short and unusually favourable to some risk assets; transaction costs, taxes, slippage, liquidity and funding are excluded. This memo is a public analytical demonstration, not personalised investment advice or a recommendation.", "Smallx"))

doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
print(OUT)
