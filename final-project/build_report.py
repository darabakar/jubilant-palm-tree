"""Build the final-project report (Word) from res.json + diag.png produced by analysis.py."""
import json, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

work, outpath = sys.argv[1], sys.argv[2]
R = json.load(open(f"{work}/res.json"))
co = {c["name"]: c for c in R["coef"]}
NAVY = RGBColor(0, 0, 0); GREY = RGBColor(0, 0, 0)
SQ = 50000

def k(x):  # $ thousands at 50,000 sq ft, rounded to $5k
    return f"${round(abs(x) * SQ / 5000) * 5:,.0f},000"
def money(x): return f"${x:,.0f}"
def mm(x): return f"${x/1e6:.2f} million"

doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(0.85); sec.top_margin = sec.bottom_margin = Inches(0.7)
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(4); st.paragraph_format.space_before = Pt(0); st.paragraph_format.line_spacing = 1.0

def para(text="", size=None, bold=False, color=None, after=None, before=None, align=None, italic=False, style=None):
    p = doc.add_paragraph(style=style)
    add(p, text, size, bold, color, italic)
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if before is not None: p.paragraph_format.space_before = Pt(before)
    if align: p.alignment = align
    return p
def add(p, text, size=None, bold=False, color=None, italic=False):
    """Add text to paragraph; **x** marks bold runs."""
    parts = text.split("**")
    for i, t in enumerate(parts):
        if not t: continue
        r = p.add_run(t); r.bold = bold or (i % 2 == 1); r.italic = italic
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = color
    return p
def heading(text, size=12, before=6):
    p = para(text, size=size, bold=True, color=NAVY, after=2, before=before)
    p.paragraph_format.keep_with_next = True
    return p
def bullet(text, size=None):
    p = doc.add_paragraph(style="List Bullet"); add(p, text, size)
    p.paragraph_format.space_after = Pt(2.5); p.paragraph_format.left_indent = Inches(0.22)
    return p
def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcol); tcPr.append(s)
def borders(table):
    tblPr = table._tbl.tblPr; b = OxmlElement("w:tblBorders")
    for edge, sz in [("top", "8"), ("bottom", "8"), ("insideH", "2")]:
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), sz); e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000" if edge != "insideH" else "BFBFBF"); b.append(e)
    tblPr.append(b)
def table(header, rows, widths, size=12, align=None, bold_rows=()):
    t = doc.add_table(rows=1 + len(rows), cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    borders(t)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths): gc.set(qn("w:w"), str(int(w * 1440)))
    for ri, row in enumerate([header] + rows):
        for ci, val in enumerate(row):
            c = t.cell(ri, ci); c.width = Inches(widths[ci]); p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0.5); p.paragraph_format.space_before = Pt(0.5); p.paragraph_format.keep_with_next = True
            r = p.add_run(str(val)); r.font.size = Pt(size); r.bold = (ri == 0) or (ri - 1 in bold_rows)
            if ri == 0: r.font.color.rgb = NAVY
            if ci > 0 or (align and align[ci] == "r"): p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if align and align[ci] == "l": p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return t
def caption(text):
    return para(text, size=12, color=GREY, italic=True, after=3, before=2)

def name_line(after):
    """Dataset number at left, author name at right, on one line."""
    from docx.enum.text import WD_TAB_ALIGNMENT
    p = para("Dataset number: 402\tDara Bakar", size=12, bold=True, color=GREY, after=after)
    p.paragraph_format.tab_stops.add_tab_stop(sec.page_width - sec.left_margin - sec.right_margin, WD_TAB_ALIGNMENT.RIGHT)
    return p

b = lambda n: co[n]["b"]; lo = lambda n: co[n]["lo"]; hi = lambda n: co[n]["hi"]
scen = {(s["loc"], s["L"], s["am"]): s for s in R["scen"]}
A = R.get("avail")

# ------------------------------------------------------------------ PART ONE
name_line(after=1)
para("Office Rental Market Analysis", size=12, bold=True, color=NAVY, after=0)
para("Part One: Executive Summary", size=12, color=GREY, after=3)

heading("What Your Space Should Cost", before=2)
c3, n3, o3 = scen[("CITY", 3, "NO")], scen[("SUBNEW", 3, "NO")], scen[("SUBOLD", 3, "NO")]
para(f"Using the 225 recent leases, I built a pricing model that explains about {R['adjr2']*100:.0f}% of the differences in rent per square foot "
     f"across the market. For the space you described (50,000 square feet, new wiring, renovated about five years ago, in a typically full "
     f"building, on a three-year lease), the expected total annual cost is about **{mm(c3['fit']*SQ)} in the city center**, "
     f"**{mm(n3['fit']*SQ)} in the newer suburb**, and **{mm(o3['fit']*SQ)} in the older suburb**. "
     f"Individual leases typically land within about {k(R['rmse'])} of these figures.")

heading("What Each Feature Is Worth")
para("All figures are annual dollars for a 50,000-square-foot lease, with the likely range in parentheses.", after=3)
w5 = R["wiring_prem"]["5"]; w0 = R["wiring_prem"]["0"]; am = R["amen_both"]
import math
r05 = -b("LogReno") * math.log(6); r520 = -b("LogReno") * (math.log(21) - math.log(6))
bullet(f"**Location is the biggest lever.** Compared with the city center, the newer suburb saves about {k(b('C(Location)[T.SUBNEW]'))} "
       f"({k(hi('C(Location)[T.SUBNEW]'))} to {k(lo('C(Location)[T.SUBNEW]'))}) and the older suburb about {k(b('C(Location)[T.SUBOLD]'))} "
       f"({k(hi('C(Location)[T.SUBOLD]'))} to {k(lo('C(Location)[T.SUBOLD]'))}).")
bullet(f"**Recent renovation is expensive, and the premium fades fast.** A space renovated five years ago costs about {k(r05)} less than a "
       f"just-renovated one, but a space renovated twenty years ago costs only a further {k(r520)} less. Building age itself does not matter once the renovation date is known.")
bullet(f"**New wiring** adds about {k(w5[0])} ({k(w5[1])} to {k(w5[2])}) in a building renovated five years ago and close to {k(w0[0])} in a "
       f"brand-new one. In buildings renovated ten or more years ago it adds nothing measurable.")
bullet(f"**A longer lease saves money, but modestly.** Each additional year of lease term lowers the annual bill by about "
       f"${-b('LeaseLen')*SQ/1000:.0f},000 (${-hi('LeaseLen')*SQ/1000:.0f},000 to ${-lo('LeaseLen')*SQ/1000:.0f},000). A ten-year lease instead of a three-year lease "
       f"saves roughly {k(7*b('LeaseLen'))} a year, so staying short-term is an affordable precaution.")
bullet(f"**Amenities.** A building restaurant adds about {k(b('Restaurant[T.YES]'))} ({k(lo('Restaurant[T.YES]'))} to {k(hi('Restaurant[T.YES]'))}). "
       f"A fitness center adds little on top: almost every building with one also has a restaurant, and the pair is worth about {k(am[0])} "
       f"({k(am[1])} to {k(am[2])}).")
bullet(f"**Fuller buildings charge more.** Each ten-point increase in building occupancy adds about {k(b('Occupancy')/10)} "
       f"({k(lo('Occupancy')/10)} to {k(hi('Occupancy')/10)}). Landlords with empty floors are where discounts are found.")
bullet(f"**Executive parking** costs roughly ${round(b('ParkSqft'),-2):,.0f} per included space per year, though this is the least certain estimate "
       f"(anywhere from almost nothing to about ${round(hi('ParkSqft'),-2):,.0f}).")
para("Exact distance to downtown, the airport or a hospital, the floor, building height, elevators, type of neighboring tenants and renewability "
     "showed no measurable effect on rent, so choose on those features freely.", before=2)

heading("How to Recognize a Bargain")
para(f"Price a listing with the model and compare the result with the asking rent. An asking rent more than about {k(R['rmse'])} a year below "
     f"the prediction beats roughly five of six comparable leases and is worth pursuing; more than {k((c3['hi']-c3['lo'])/2)} below is exceptional, "
     f"so check for hidden problems first.")

heading("The Property Now Available")
if A:
    a = A["row"]; pred_tot = A["fit"] * a["SqftLease"]; diff = a["RentTotal"] - pred_tot; pct = diff / pred_tot * 100
    loT, hiT = A["lo"] * a["SqftLease"], A["hi"] * a["SqftLease"]
    locname = {"CITY": "city-center", "SUBNEW": "newer-suburb", "SUBOLD": "older-suburb"}[a["Location"]]
    if a["RentTotal"] < loT: verdict = "an exceptionally good deal, priced below the range in which nearly all comparable leases fall; confirm there is no hidden problem with the space"
    elif diff < -R["rmse"] * a["SqftLease"]: verdict = "a good deal, clearly below what the market normally charges for this kind of space"
    elif diff < 0: verdict = "slightly below the market price, but within the normal variation between similar leases, so not a clear bargain"
    elif diff <= R["rmse"] * a["SqftLease"]: verdict = "slightly above the market price, within the normal variation between similar leases; there is room to negotiate"
    elif a["RentTotal"] <= hiT: verdict = "a poor deal, clearly above what the market normally charges for this kind of space"
    else: verdict = "a bad deal, priced above the range in which nearly all comparable leases fall"
    para(f"The available {a['SqftLease']:,.0f}-square-foot {locname} space is offered at **{money(a['RentTotal'])} per year**. "
         f"The model prices a space with its features at **{money(round(pred_tot,-3))}**, with nearly all comparable leases between "
         f"{money(round(loT,-3))} and {money(round(hiT,-3))}. The asking rent is therefore **{money(round(abs(diff),-3))} per year "
         f"({abs(pct):.1f}%) {'below' if diff<0 else 'above'} the predicted rent**. This is {verdict}."
         + (f" The building is only {a['Occupancy']*100:.0f}% occupied, which normally means a lower rent, so you are in a strong position to negotiate; "
            f"I would not sign above roughly {money(round(pred_tot,-4))}." if diff > 0 and a['Occupancy'] < 0.7 else ""))
else:
    para("[PENDING: the available-property file (available_402.txt) has not been supplied yet. This paragraph will state the asking rent, "
         "the model's predicted rent, and the difference in annual dollars and as a percentage.]", italic=True, color=RGBColor(0xB0, 0x30, 0x30))
para("Estimates assume the flat market continues and exclude scheduled rent increases.",
     size=12, color=GREY, italic=True, before=2)


# ------------------------------------------------------------------ PART TWO
name_line(after=0).paragraph_format.page_break_before = True
para("Part Two: Technical Summary", size=12, bold=True, color=NAVY, after=3)
S = 12
heading("1. Data, Response and Cleaning", before=2)
para("The response is rent per square foot, RentSqft = RentTotal / SqftLease. Dividing by size removes the dominant scale effect and "
     "stabilizes the error variance. Two derived predictors follow the same logic: InvSqft = 1/SqftLease, whose coefficient is the fixed dollar cost "
     "of a lease, and ParkSqft = Parking/SqftLease, whose coefficient is the annual dollar cost of one parking space. "
     "Three of the 225 leases were removed before fitting (row numbers refer to data rows of data_402.txt), leaving n = 222:", size=S, after=2)
bullet("**Row 54:** RentTotal of $20.75 million on 27,161 sq ft ($764/sq ft, against a maximum of $56 elsewhere); a recording error.", size=S)
bullet("**Row 197:** negative RentTotal (−$345,076); a recording error.", size=S)
bullet("**Row 158:** a 185 sq ft lease, more than five times smaller than the next smallest (1,023 sq ft). Its value of 1/SqftLease is 0.0054 against a maximum of 0.0010 "
       "elsewhere, and by itself it moves the InvSqft slope from 6,730 to 4,280 and the ParkSqft slope from 1,236 to 2,046. "
       "It is irrelevant to a 50,000 sq ft tenant.", size=S)

heading("2. Final Model")
para("RentSqft = β₀ + β₁·InvSqft + β₂·ParkSqft + β₃·LeaseLen + β₄·log(1+Renovation) + β₅·Wiring + β₆·Wiring×log(1+Renovation) "
     "+ β₇·SuburbNew + β₈·SuburbOld + β₉·Occupancy + β₁₀·Restaurant + β₁₁·Exercise + ε", size=S, italic=True, after=3)
names = [("Intercept", "Intercept (city center)"), ("InvSqft", "InvSqft (1/sq ft)"), ("ParkSqft", "ParkSqft (spaces/sq ft)"), ("LeaseLen", "LeaseLen (years)"),
         ("LogReno", "log(1 + Renovation)"), ("Wiring[T.YES]", "Wiring = Yes"), ("Wiring[T.YES]:LogReno", "Wiring × log(1 + Renovation)"),
         ("C(Location)[T.SUBNEW]", "Location = new suburb"), ("C(Location)[T.SUBOLD]", "Location = old suburb"), ("Occupancy", "Occupancy (0 to 1)"),
         ("Restaurant[T.YES]", "Restaurant = Yes"), ("Exercise[T.YES]", "Exercise = Yes")]
def fmt(x): return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.2f}"
def pf(p): return "<0.0001" if p < 1e-4 else f"{p:.4f}"
rows = [[lab, fmt(co[n]["b"]), fmt(co[n]["se"]), f"{co[n]['t']:.2f}", pf(co[n]["p"]), f"{fmt(co[n]['lo'])} to {fmt(co[n]['hi'])}"] for n, lab in names]
table(["Term", "Estimate", "Std. error", "t", "p-value", "95% CI"], rows, [2.25, 0.9, 0.9, 0.7, 0.8, 1.25], align=["l"] + ["r"] * 5)
caption(f"Table 1. Least-squares fit, response RentSqft ($/sq ft per year). n = {R['n']}; R² = {R['r2']:.3f}; adjusted R² = {R['adjr2']:.3f}; "
        f"RMSE = ${R['rmse']:.2f}/sq ft; F({R['dfm']:.0f}, {R['dfr']:.0f}) = {R['F']:.1f}, p < 0.0001.")

heading("3. Modeling Choices")
dF = R["dropF"]
bullet("**Renovation enters as log(1 + years).** The renovation premium decays quickly and then flattens, and the residuals show no remaining pattern (Figure 1D). "
       "Replacing a linear term with the log raised adjusted R² from 0.800 to 0.849; an added quadratic in the log was not significant (p = 0.24).", size=S)
bullet(f"**Wiring × renovation interaction** (p < 0.0001; adjusted R² 0.849 to {R['adjr2']:.3f}). New wiring commands a premium only in recently renovated space: "
       f"${R['wiring_prem']['0'][0]:.2f}/sq ft at 0 years, ${R['wiring_prem']['5'][0]:.2f} at 5 years (95% CI {R['wiring_prem']['5'][1]:.2f} to {R['wiring_prem']['5'][2]:.2f}), "
       f"and indistinguishable from zero at 10 years ({R['wiring_prem']['10'][0]:.2f}; CI {R['wiring_prem']['10'][1]:.2f} to {R['wiring_prem']['10'][2]:.2f}). "
       "Only 9 wired buildings were renovated more than 10 years ago, so the interaction should not be extrapolated beyond that.", size=S)
bullet(f"**Excluded predictors (stepwise).** Backward stepwise elimination at the 0.05 level, starting from all candidate predictors, removes Age, DistCity, DistAirp, DriveAirp, "
       f"DistHosp, FloorsBldg, SqftFloor, Elevators, FloorLease, Renewable and FirmType. None is significant when added back to the final model (smallest p = 0.13), "
       f"and adjusted R² falls to {dF[4]:.3f} with all of them included. Age is strongly correlated with Renovation (r = 0.67; p = 0.98 once Renovation is in), and DistAirp and DriveAirp "
       "are nearly redundant (r = 0.96). Location absorbs the distance effects.", size=S)
bullet(f"**Exercise is retained** although stepwise would also drop it (p = {co['Exercise[T.YES]']['p']:.2f}), because the client asked about it and it is confounded with Restaurant "
       f"(40 of 41 fitness buildings also have a restaurant). The combined restaurant-plus-fitness premium is ${R['amen_both'][0]:.2f}/sq ft (CI {R['amen_both'][1]:.2f} to {R['amen_both'][2]:.2f}).", size=S)
bullet("**Other terms screened.** Location × LeaseLen raised adjusted R² to 0.867 (p = 0.003 for the added terms), but it was one of about twenty interaction and curvature terms tried, "
       "so its p-value overstates the evidence, and its individual slopes are imprecise (p = 0.08 and 0.04). It was left out for parsimony. "
       "A log(RentSqft) response did not fit better (adjusted R² 0.838 on the log scale; R² 0.855 against 0.868 after back-transforming) and did not improve the residual plots.", size=S)

heading("4. Diagnostics")
doc.add_picture(f"{work}/diag.png", width=Inches(6.8)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.paragraphs[-1].paragraph_format.space_after = Pt(0)
caption("Figure 1. (A) Actual against predicted rent. (B) Residuals against predicted rent. (C) Histogram of the residuals. "
        "(D) Residuals against years since renovation, by wiring status.")
vmax = max(v for n, v in R["vif"].items() if "Wiring" not in n)
sd = R["sd_loc"]
para(f"**Linearity.** Residuals show no curvature against predicted rent (1B) or against years since renovation (1D). "
     f"**Normality.** The histogram of residuals is bell-shaped (1C): {R['within1']*100:.0f}% of residuals lie within 1 RMSE of zero and {R['within2']*100:.0f}% within 2 RMSE, "
     f"close to the 68% and 95% of the empirical rule, which supports using predicted rent ± 2 RMSE as an approximate 95% range. "
     f"**Constant variance.** The spread of the residuals is roughly constant across predicted rent (1B). It differs slightly by location: residual SD ranges from ${sd['CITY']:.2f} in the city to "
     f"${sd['SUBOLD']:.2f} in the old suburb, so the ± 2 RMSE range is slightly too narrow for old-suburb space. "
     f"**Outliers.** After cleaning, only {R['n_std3']} of 222 residuals is more than 3 RMSE from zero; refitting without the three largest residuals changes no conclusion. "
     f"**Collinearity.** The predictors are not strongly correlated: the largest correlations are Restaurant with Exercise (r = 0.69) and InvSqft with ParkSqft (r = 0.58). "
     "**Independence.** The leases are separate properties with no time ordering in the file; several leases in the same building would be the main threat.", size=S)

heading("5. Scenarios for the Client's Space")
rows = []
for loc, lab in [("CITY", "City center"), ("SUBNEW", "New suburb"), ("SUBOLD", "Old suburb")]:
    for L in [3, 10]:
        for amn, al in [("NO", "None"), ("YES", "Both")]:
            s = scen[(loc, L, amn)]
            rows.append([lab, f"{L} yr", al, f"{s['fit']:.2f}", f"{s['lo']:.2f} to {s['hi']:.2f}", f"{s['fit']*SQ/1e6:.2f}", f"{s['lo']*SQ/1e6:.2f} to {s['hi']*SQ/1e6:.2f}"])
table(["Location", "Lease", "Amenities", "$/sq ft", "Range", "$M/year", "Range ($M)"], rows,
      [1.05, 0.6, 0.95, 0.85, 1.4, 0.85, 1.2], align=["l", "l", "l", "r", "r", "r", "r"])
caption(f"Table 2. Predictions for 50,000 sq ft with new wiring, renovated 5 years ago, occupancy 0.88 (sample median) and no included parking. Both = restaurant and fitness center. Ranges are predicted rent ± 2 RMSE (approximately 95%). "
        f"The fixed-cost term contributes only ${b('InvSqft')/SQ:.2f}/sq ft at this size.")

heading("6. Evaluation of the Available Property")
if A:
    a = A["row"]; sqft = a["SqftLease"]; pred_tot = A["fit"] * sqft; diff = a["RentTotal"] - pred_tot
    z = (a["RentTotal"] / sqft - A["fit"]) / A["se_pred"]
    extr = [f"{nm} = {a[nm]:,.2f} (historical range {A[nm+'_rng'][0]:,.2f} to {A[nm+'_rng'][1]:,.2f})" for nm in ["SqftLease", "Renovation", "LeaseLen", "Occupancy"]
            if not (A[nm + "_rng"][0] <= a[nm] <= A[nm + "_rng"][1])]
    para(f"Inputs: {sqft:,.0f} sq ft; {a['Location']}; lease {a['LeaseLen']:.0f} years; renovated {a['Renovation']:.0f} years ago; Wiring {a['Wiring']}; "
         f"occupancy {a['Occupancy']:.2f}; Restaurant {a['Restaurant']}; Exercise {a['Exercise']}; {a['Parking']:.0f} parking spaces. "
         "The property was not used in fitting.", size=S, after=3)
    table(["", "$/sq ft", "Annual rent"],
          [["Asking rent", f"{a['RentTotal']/sqft:.2f}", money(a["RentTotal"])],
           ["Predicted rent", f"{A['fit']:.2f}", money(pred_tot)],
           ["Predicted ± 1 RMSE (about 68%)", f"{A['lo1']:.2f} to {A['hi1']:.2f}", f"{money(A['lo1']*sqft)} to {money(A['hi1']*sqft)}"],
           ["Predicted ± 2 RMSE (about 95%)", f"{A['lo']:.2f} to {A['hi']:.2f}", f"{money(A['lo']*sqft)} to {money(A['hi']*sqft)}"],
           ["Asking minus predicted", f"{a['RentTotal']/sqft-A['fit']:+.2f}", f"{'−' if diff<0 else '+'}{money(abs(diff))} ({diff/pred_tot*100:+.1f}%)"]],
          [2.6, 1.5, 2.5], align=["l", "r", "r"], bold_rows=(4,))
    caption("Table 3. Asking rent of the available property against the model prediction.")
    inside = A["lo"] <= a["RentTotal"] / sqft <= A["hi"]
    para(f"The asking rent is ${abs(a['RentTotal']/sqft-A['fit']):.2f}/sq ft {'below' if z<0 else 'above'} the predicted value, about {abs(a['RentTotal']/sqft-A['fit'])/R['rmse']:.1f} times the model RMSE, and is "
         f"{'inside' if inside else 'outside'} the ± 2 RMSE range. "
         + ("All inputs lie within the range of the historical data, so the model is not extrapolating." if not extr else "Caution, extrapolation: " + "; ".join(extr) + ".")
         + " The verdict is not sensitive to specification: without the wiring interaction, with linear renovation, with Location × LeaseLen added, or with row 158 retained, "
           "the prediction stays between $30.73 and $32.83/sq ft and the asking rent is more than 2 RMSE above it in every case.", size=S)
else:
    para("[PENDING: requires available_402.txt.]", italic=True, color=RGBColor(0xB0, 0x30, 0x30))
heading("References")
wc = para("", after=0)
add(wc, "Anthropic. (2026). ")
add(wc, "Claude Code", italic=True)
add(wc, " [Large language model]. https://claude.ai/code")
wc.paragraph_format.left_indent = Inches(0.5); wc.paragraph_format.first_line_indent = Inches(-0.5)
para("Use of AI: Claude Code was used to run the regression analysis, produce the tables and figure, and draft both parts of this report.", before=4, after=0)
doc.save(outpath)
