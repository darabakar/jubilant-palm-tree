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
NAVY = RGBColor(0x1F, 0x3A, 0x5F); GREY = RGBColor(0x55, 0x55, 0x55)
SQ = 50000

def k(x):  # $ thousands at 50,000 sq ft, rounded to $5k
    return f"${round(abs(x) * SQ / 5000) * 5:,.0f},000"
def money(x): return f"${x:,.0f}"
def mm(x): return f"${x/1e6:.2f} million"

doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(0.85); sec.top_margin = sec.bottom_margin = Inches(0.7)
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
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
def heading(text, size=12.5, before=7):
    p = para(text, size=size, bold=True, color=NAVY, after=2, before=before)
    pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
    for a, v in [("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "1F3A5F")]: bt.set(qn(a), v)
    b.append(bt); pPr.append(b); p.paragraph_format.keep_with_next = True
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
        e.set(qn("w:color"), "1F3A5F" if edge != "insideH" else "D0D0D0"); b.append(e)
    tblPr.append(b)
def table(header, rows, widths, size=8.5, align=None, bold_rows=()):
    t = doc.add_table(rows=1 + len(rows), cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    borders(t)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths): gc.set(qn("w:w"), str(int(w * 1440)))
    for ri, row in enumerate([header] + rows):
        for ci, val in enumerate(row):
            c = t.cell(ri, ci); c.width = Inches(widths[ci]); p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0.5); p.paragraph_format.space_before = Pt(0.5)
            r = p.add_run(str(val)); r.font.size = Pt(size); r.bold = (ri == 0) or (ri - 1 in bold_rows)
            if ri == 0: shade(c, "E8EDF3"); r.font.color.rgb = NAVY
            if ci > 0 or (align and align[ci] == "r"): p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if align and align[ci] == "l": p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return t
def caption(text):
    return para(text, size=8.5, color=GREY, italic=True, after=3, before=2)

b = lambda n: co[n]["b"]; lo = lambda n: co[n]["lo"]; hi = lambda n: co[n]["hi"]
scen = {(s["loc"], s["L"], s["am"]): s for s in R["scen"]}
A = R.get("avail")

# ------------------------------------------------------------------ PART ONE
para("Dataset number: 402", size=10.5, bold=True, color=GREY, after=1)
para("Office Rental Market Analysis", size=19, bold=True, color=NAVY, after=0)
para("Part One: Executive Summary", size=12, color=GREY, after=6)

heading("What your space should cost", before=2)
c3, n3, o3 = scen[("CITY", 3, "NO")], scen[("SUBNEW", 3, "NO")], scen[("SUBOLD", 3, "NO")]
para(f"Using the 225 recent leases, I built a pricing model that explains about {R['adjr2']*100:.0f}% of the differences in rent per square foot "
     f"across the market. For the space you described (50,000 square feet, new wiring, renovated about five years ago, in a typically full "
     f"building, on a three-year lease), the expected total annual cost is about **{mm(c3['fit']*SQ)} in the city center**, "
     f"**{mm(n3['fit']*SQ)} in the newer suburb**, and **{mm(o3['fit']*SQ)} in the older suburb**. "
     f"Comparable leases are not priced identically: most fall within about {k(R['rmse'])} of these figures, and nearly all within about "
     f"{k((c3['hi']-c3['lo'])/2)}.")

heading("What each feature is worth")
para("All figures are annual dollars for a 50,000-square-foot lease, with the likely range in parentheses.", after=3)
w5 = R["wiring_prem"]["5"]; w0 = R["wiring_prem"]["0"]; am = R["amen_both"]
import math
r05 = -b("LogReno") * math.log(6); r520 = -b("LogReno") * (math.log(21) - math.log(6))
bullet(f"**Location is the biggest lever.** Compared with the city center, the newer suburb saves about {k(b('C(Location)[T.SUBNEW]'))} "
       f"({k(hi('C(Location)[T.SUBNEW]'))} to {k(lo('C(Location)[T.SUBNEW]'))}) and the older suburb about {k(b('C(Location)[T.SUBOLD]'))} "
       f"({k(hi('C(Location)[T.SUBOLD]'))} to {k(lo('C(Location)[T.SUBOLD]'))}). Within each area, exact distance to downtown, the airport or a hospital does not move the price.")
bullet(f"**Recent renovation is expensive, and the premium fades fast.** A space renovated five years ago costs about {k(r05)} less than a "
       f"just-renovated one, but a space renovated twenty years ago costs only a further {k(r520)} less. The age of the building itself does not matter once "
       f"the renovation date is known, so an old building with a recent renovation is priced like a new one.")
bullet(f"**New wiring** adds about {k(w5[0])} ({k(w5[1])} to {k(w5[2])}) in a building renovated five years ago and close to {k(w0[0])} in a "
       f"brand-new one. In buildings renovated ten or more years ago it adds nothing measurable.")
bullet(f"**A longer lease saves money, but modestly.** Each additional year of lease term lowers the annual bill by about "
       f"${-b('LeaseLen')*SQ/1000:.0f},000 (${-hi('LeaseLen')*SQ/1000:.0f},000 to ${-lo('LeaseLen')*SQ/1000:.0f},000). A ten-year lease instead of a three-year lease "
       f"saves roughly {k(7*b('LeaseLen'))} a year, about 7% of a city-center rent. Staying short-term is an affordable precaution.")
bullet(f"**Amenities.** A building restaurant adds about {k(b('Restaurant[T.YES]'))} ({k(lo('Restaurant[T.YES]'))} to {k(hi('Restaurant[T.YES]'))}). "
       f"Nearly every building with a fitness center also has a restaurant, so the two are best priced as a package worth about {k(am[0])} "
       f"({k(am[1])} to {k(am[2])}); the fitness center on its own adds little.")
bullet(f"**Fuller buildings charge more.** Each ten-point increase in building occupancy adds about {k(b('Occupancy')/10)} "
       f"({k(lo('Occupancy')/10)} to {k(hi('Occupancy')/10)}). Landlords with empty floors are where discounts are found.")
bullet(f"**Executive parking** costs roughly ${round(b('ParkSqft'),-2):,.0f} per included space per year, though this is the least certain estimate "
       f"(anywhere from almost nothing to about ${round(hi('ParkSqft'),-2):,.0f}).")
para("The floor of the lease, building height, number of elevators, type of neighboring tenants and whether the lease is renewable showed no "
     "measurable effect on rent, so you can choose on those features freely.", before=2)

heading("How to recognize a bargain")
para(f"Price any new listing with the model and compare the result with the asking rent. An asking rent more than about {k(R['rmse'])} a year below "
     f"the predicted figure is better than roughly five out of six comparable leases and is worth pursuing; one more than about "
     f"{k((c3['hi']-c3['lo'])/2)} below would be exceptional, and you should first check that nothing is wrong with the space.")

heading("The property now available")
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
    para(f"The available {a['SqftLease']:,.0f}-square-foot {locname} space ({a['LeaseLen']:.0f}-year lease) is offered at **{money(a['RentTotal'])} per year**. "
         f"The model prices a space with its features at **{money(round(pred_tot,-3))}**, with nearly all comparable leases between "
         f"{money(round(loT,-3))} and {money(round(hiT,-3))}. The asking rent is therefore **{money(round(abs(diff),-3))} per year "
         f"({abs(pct):.1f}%) {'below' if diff<0 else 'above'} the predicted rent**. This is {verdict}."
         + (f" The building is only {a['Occupancy']*100:.0f}% occupied, which normally means a lower rent, so you are in a strong position to negotiate; "
            f"I would not sign above roughly {money(round(pred_tot,-4))}." if diff > 0 and a['Occupancy'] < 0.7 else ""))
else:
    para("[PENDING: the available-property file (available_402.txt) has not been supplied yet. This paragraph will state the asking rent, "
         "the model's predicted rent, and the difference in annual dollars and as a percentage.]", italic=True, color=RGBColor(0xB0, 0x30, 0x30))
para("These estimates assume the market stays as flat as it has been for the past two years and do not include scheduled rent increases within a lease.",
     size=9, color=GREY, italic=True, before=2)

doc.add_page_break()
# ------------------------------------------------------------------ PART TWO
para("Dataset number: 402", size=9.5, bold=True, color=GREY, after=0)
para("Part Two: Technical Summary", size=15, bold=True, color=NAVY, after=3)
S = 9.5
heading("1. Data, response and cleaning", before=2)
para("The response is rent per square foot, RentSqft = RentTotal / SqftLease. Dividing by size removes the dominant scale effect and "
     "stabilizes the error variance. Two derived predictors follow the same logic: InvSqft = 1/SqftLease, whose coefficient is the fixed dollar cost "
     "of a lease, and ParkSqft = Parking/SqftLease, whose coefficient is the annual dollar cost of one parking space. "
     "Three of the 225 leases were removed before fitting (row numbers refer to data rows of data_402.txt), leaving n = 222:", size=S, after=2)
bullet("**Row 54:** RentTotal of $20.75 million on 27,161 sq ft ($764/sq ft, against a maximum of $56 elsewhere); a recording error.", size=S)
bullet("**Row 197:** negative RentTotal (−$345,076); a recording error.", size=S)
bullet("**Row 158:** a 185 sq ft lease, five times smaller than the next smallest (1,023 sq ft). Because of the 1/SqftLease scale it has leverage 0.85 and "
       "Cook's D 2.5 in the final specification and by itself moves the InvSqft slope from 6,730 to 4,280 and the ParkSqft slope from 1,236 to 2,046. "
       "It is irrelevant to a 50,000 sq ft tenant.", size=S)

heading("2. Final model")
para("RentSqft = β₀ + β₁·InvSqft + β₂·ParkSqft + β₃·LeaseLen + β₄·log(1+Renovation) + β₅·Wiring + β₆·Wiring×log(1+Renovation) "
     "+ β₇·SuburbNew + β₈·SuburbOld + β₉·Occupancy + β₁₀·Restaurant + β₁₁·Exercise + ε", size=S, italic=True, after=3)
names = [("Intercept", "Intercept (city center)"), ("InvSqft", "InvSqft (1/sq ft)"), ("ParkSqft", "ParkSqft (spaces/sq ft)"), ("LeaseLen", "LeaseLen (years)"),
         ("LogReno", "log(1 + Renovation)"), ("Wiring[T.YES]", "Wiring = Yes"), ("Wiring[T.YES]:LogReno", "Wiring = Yes × log(1 + Renovation)"),
         ("C(Location)[T.SUBNEW]", "Location = new suburb"), ("C(Location)[T.SUBOLD]", "Location = old suburb"), ("Occupancy", "Occupancy (fraction 0–1)"),
         ("Restaurant[T.YES]", "Restaurant = Yes"), ("Exercise[T.YES]", "Exercise = Yes")]
def fmt(x): return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.2f}"
def pf(p): return "<0.0001" if p < 1e-4 else f"{p:.4f}"
rows = [[lab, fmt(co[n]["b"]), fmt(co[n]["se"]), f"{co[n]['t']:.2f}", pf(co[n]["p"]), f"{fmt(co[n]['lo'])} to {fmt(co[n]['hi'])}", fmt(co[n]["serob"])] for n, lab in names]
table(["Term", "Estimate", "Std. error", "t", "p-value", "95% CI", "Robust SE"], rows, [2.35, 0.75, 0.75, 0.6, 0.7, 1.25, 0.75], align=["l"] + ["r"] * 6)
caption(f"Table 1. Least-squares fit, response RentSqft ($/sq ft per year). n = {R['n']}; R² = {R['r2']:.3f}; adjusted R² = {R['adjr2']:.3f}; "
        f"RMSE = ${R['rmse']:.2f}/sq ft; F({R['dfm']:.0f}, {R['dfr']:.0f}) = {R['F']:.1f}, p < 0.0001; leave-one-out RMSE = ${R['loocv']:.2f}. "
        f"Robust SE = heteroscedasticity-consistent (HC3).")

heading("3. Modeling choices")
dF = R["dropF"]
bullet("**Renovation enters as log(1 + years).** The renovation premium decays quickly and then flattens (Figure 1D). "
       "Replacing a linear term with the log raised adjusted R² from 0.800 to 0.849; an added quadratic in the log was not significant (p = 0.24).", size=S)
bullet(f"**Wiring × renovation interaction** (p < 0.0001; adjusted R² 0.849 to {R['adjr2']:.3f}). New wiring commands a premium only in recently renovated space: "
       f"${R['wiring_prem']['0'][0]:.2f}/sq ft at 0 years, ${R['wiring_prem']['5'][0]:.2f} at 5 years (95% CI {R['wiring_prem']['5'][1]:.2f} to {R['wiring_prem']['5'][2]:.2f}), "
       f"and indistinguishable from zero at 10 years ({R['wiring_prem']['10'][0]:.2f}; CI {R['wiring_prem']['10'][1]:.2f} to {R['wiring_prem']['10'][2]:.2f}). "
       "Only 9 wired buildings were renovated more than 10 years ago, so the interaction should not be extrapolated beyond that.", size=S)
bullet(f"**Excluded predictors.** Age, DistCity, DistAirp, DriveAirp, DistHosp, FloorsBldg, SqftFloor, Elevators, FloorLease, Renewable and FirmType add nothing jointly: "
       f"partial F({dF[1]:.0f}, {dF[2]:.0f}) = {dF[0]:.2f}, p = {dF[3]:.2f}, and adjusted R² falls to {dF[4]:.3f} with them. "
       "Age is collinear with Renovation (r = 0.67; p = 0.98 once Renovation is in), and DistAirp and DriveAirp are nearly redundant (r = 0.96). "
       "Location absorbs the distance effects.", size=S)
bullet(f"**Exercise is retained** although not significant alone (p = {co['Exercise[T.YES]']['p']:.2f}) because the client asked about it and it is confounded with Restaurant "
       f"(40 of 41 fitness buildings also have a restaurant). The combined restaurant-plus-fitness premium is ${R['amen_both'][0]:.2f}/sq ft (CI {R['amen_both'][1]:.2f} to {R['amen_both'][2]:.2f}).", size=S)
bullet("**Other terms screened.** Location × LeaseLen raised adjusted R² to 0.867 (p = 0.003), but it was one of about twenty interaction and curvature terms tried, "
       "is borderline after a Bonferroni adjustment (0.003 × 20 ≈ 0.06) and has imprecise individual slopes (p = 0.08 and 0.04), so it was left out for parsimony. "
       "The Wiring × renovation term survives the same adjustment. A log(RentSqft) response did not fit better (adjusted R² 0.838 on the log scale; R² 0.855 against 0.868 after back-transforming) and did not remove the mild heteroscedasticity.", size=S)

heading("4. Diagnostics")
doc.add_picture(f"{work}/diag.png", width=Inches(6.8)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.paragraphs[-1].paragraph_format.space_after = Pt(0)
caption("Figure 1. (A) Calibration. (B) Studentized residuals against fitted values. (C) Normal quantile plot of studentized residuals. "
        "(D) Partial residuals for renovation with fitted curves by wiring status.")
vmax = max(v for n, v in R["vif"].items() if "Wiring" not in n)
sd = R["sd_loc"]
para(f"**Linearity and normality.** Residuals show no curvature against fitted values (1B) and follow the normal line closely (1C; Shapiro–Wilk p = {R['sw_p']:.2f}). "
     f"**Constant variance.** The Breusch–Pagan test rejects (p = {R['bp_p']:.3f}), but the departure is mild: residual SD ranges from ${sd['CITY']:.2f} in the city to "
     f"${sd['SUBOLD']:.2f} in the old suburb. HC3 robust standard errors (Table 1) leave every conclusion unchanged, so prediction intervals for old-suburb space are slightly optimistic. "
     f"**Influence.** After cleaning, the largest Cook's D is {R['maxcook']:.2f} and the largest leverage {R['maxlev']:.2f}; {R['n_rst3']} of 222 studentized residuals exceed 3 in absolute value. "
     f"**Collinearity.** VIFs are at most {vmax:.1f}, apart from Wiring and its interaction (6.8 and 6.3), which is structural. "
     "**Independence.** The leases are a cross-section with no time ordering in the file, so autocorrelation was not tested; several leases in the same building would be the main threat.", size=S)

heading("5. Scenarios for the client's space")
rows = []
for loc, lab in [("CITY", "City center"), ("SUBNEW", "New suburb"), ("SUBOLD", "Old suburb")]:
    for L in [3, 10]:
        for amn, al in [("NO", "None"), ("YES", "Restaurant + fitness")]:
            s = scen[(loc, L, amn)]
            rows.append([lab, f"{L} years", al, f"{s['fit']:.2f}", f"{s['lo']:.2f} to {s['hi']:.2f}", f"{s['fit']*SQ/1e6:.2f}", f"{s['lo']*SQ/1e6:.2f} to {s['hi']*SQ/1e6:.2f}"])
table(["Location", "Lease", "Amenities", "Predicted $/sq ft", "95% prediction interval", "Annual rent ($M)", "95% PI ($M)"], rows,
      [1.05, 0.7, 1.45, 1.05, 1.35, 1.0, 1.1], align=["l", "l", "l", "r", "r", "r", "r"], size=8.5)
caption(f"Table 2. Predictions for 50,000 sq ft with new wiring, renovated 5 years ago, occupancy 0.88 (sample median) and no included parking. "
        f"The fixed-cost term contributes only ${b('InvSqft')/SQ:.2f}/sq ft at this size.")

heading("6. Evaluation of the available property")
if A:
    a = A["row"]; sqft = a["SqftLease"]; pred_tot = A["fit"] * sqft; diff = a["RentTotal"] - pred_tot
    z = (a["RentTotal"] / sqft - A["fit"]) / A["se_pred"]
    extr = [f"{nm} = {a[nm]:,.2f} (training range {A[nm+'_rng'][0]:,.2f} to {A[nm+'_rng'][1]:,.2f})" for nm in ["SqftLease", "Renovation", "LeaseLen", "Occupancy"]
            if not (A[nm + "_rng"][0] <= a[nm] <= A[nm + "_rng"][1])]
    para(f"Inputs: {sqft:,.0f} sq ft; {a['Location']}; lease {a['LeaseLen']:.0f} years; renovated {a['Renovation']:.0f} years ago; Wiring {a['Wiring']}; "
         f"occupancy {a['Occupancy']:.2f}; Restaurant {a['Restaurant']}; Exercise {a['Exercise']}; {a['Parking']:.0f} parking spaces. "
         "The property was not used in fitting.", size=S, after=3)
    table(["", "$/sq ft", "Annual rent"],
          [["Asking rent", f"{a['RentTotal']/sqft:.2f}", money(a["RentTotal"])],
           ["Predicted rent", f"{A['fit']:.2f}", money(pred_tot)],
           ["95% prediction interval", f"{A['lo']:.2f} to {A['hi']:.2f}", f"{money(A['lo']*sqft)} to {money(A['hi']*sqft)}"],
           ["50% prediction interval", f"{A['lo50']:.2f} to {A['hi50']:.2f}", f"{money(A['lo50']*sqft)} to {money(A['hi50']*sqft)}"],
           ["Asking minus predicted", f"{a['RentTotal']/sqft-A['fit']:+.2f}", f"{'−' if diff<0 else '+'}{money(abs(diff))} ({diff/pred_tot*100:+.1f}%)"]],
          [2.2, 1.6, 2.6], align=["l", "r", "r"], size=9, bold_rows=(4,))
    caption("Table 3. Asking rent of the available property against the model prediction.")
    inside = A["lo"] <= a["RentTotal"] / sqft <= A["hi"]
    para(f"The asking rent lies {abs(z):.2f} prediction standard errors {'below' if z<0 else 'above'} the predicted value (SE of prediction ${A['se_pred']:.2f}/sq ft) and is "
         f"{'inside' if inside else 'outside'} the 95% prediction interval. Leverage of the new point is {A['lev']:.3f} (training mean {12/222:.3f}). "
         + ("All inputs lie within the range of the training data, so this is an interpolation." if not extr else "Caution, extrapolation: " + "; ".join(extr) + ".")
         + " The verdict is not sensitive to specification: without the wiring interaction, with linear renovation, with Location × LeaseLen added, or with row 158 retained, "
           "the prediction stays between $30.73 and $32.83/sq ft and the asking rent exceeds the upper 95% prediction limit in every case.", size=S)
else:
    para("[PENDING: requires available_402.txt.]", italic=True, color=RGBColor(0xB0, 0x30, 0x30))
doc.save(outpath)
