"""Build the final-project report (Word) from res.json + diag.png produced by analysis.py."""
import json, math, sys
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

b = lambda n: co[n]["b"]; lo = lambda n: co[n]["lo"]; hi = lambda n: co[n]["hi"]; se = lambda n: co[n]["se"]
scen = {(s["loc"], s["L"], s["am"]): s for s in R["scen"]}
A = R.get("avail"); rm = R["rmse"]
SN, SO = "C(Location)[T.SUBNEW]", "C(Location)[T.SUBOLD]"
def pv(p): return "p < 0.0001" if p < 1e-4 else f"p = {p:.4f}" if p < 0.001 else f"p = {p:.3f}" if p < 0.0095 else f"p = {p:.2f}"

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
     f"Individual leases typically land within about {k(rm)} of these figures.")

heading("What Each Feature Is Worth")
para("All figures are annual dollars for a 50,000-square-foot lease, with the likely range in parentheses.", after=3)
w0, w5 = R["wiring_prem"]["0"], R["wiring_prem"]["5"]; l1, l2 = R["loc50"]["SUBNEW"], R["loc50"]["SUBOLD"]
r05 = -b("LogReno") * math.log(6); r520 = -b("LogReno") * (math.log(21) - math.log(6))
bullet(f"**Location is the biggest lever.** Compared with the city center, the newer suburb saves about {k(l1[0])} "
       f"({k(l1[2])} to {k(l1[1])}) and the older suburb about {k(l2[0])} ({k(l2[2])} to {k(l2[1])}).")
bullet(f"**Recent renovation is expensive, and the premium fades fast.** A space renovated five years ago costs about {k(r05)} less than a "
       f"just-renovated one, but a space renovated twenty years ago costs only a further {k(r520)} less. Building age itself does not matter once the renovation date is known.")
bullet(f"**New wiring** adds about {k(w5[0])} ({k(w5[1])} to {k(w5[2])}) in a building renovated five years ago and close to {k(w0[0])} in a "
       f"brand-new one. In buildings renovated ten or more years ago it adds nothing measurable.")
bullet(f"**A longer lease saves money, but modestly.** Each additional year of lease term lowers the annual bill by about "
       f"${-b('LeaseLen')*SQ/1000:.0f},000 (${-hi('LeaseLen')*SQ/1000:.0f},000 to ${-lo('LeaseLen')*SQ/1000:.0f},000). A ten-year lease instead of a three-year lease "
       f"saves roughly {k(7*b('LeaseLen'))} a year, so staying short-term is an affordable precaution.")
bullet(f"**Amenities.** A building restaurant adds about {k(b('Restaurant[T.YES]'))} ({k(lo('Restaurant[T.YES]'))} to {k(hi('Restaurant[T.YES]'))}). "
       f"A fitness center adds nothing measurable on top of that; almost every building that has one also has a restaurant.")
bullet(f"**Fuller buildings charge more.** Each ten-point increase in building occupancy adds about {k(b('Occupancy')/10)} "
       f"({k(lo('Occupancy')/10)} to {k(hi('Occupancy')/10)}). Landlords with empty floors are where discounts are found.")
bullet(f"**Executive parking** costs roughly ${round(b('ParkSqft'),-2):,.0f} per included space per year, though this is the least certain estimate "
       f"(anywhere from nothing to about ${round(hi('ParkSqft'),-2):,.0f}).")
para("Exact distance to downtown, the airport or a hospital, the floor, building height, elevators, type of neighboring tenants and renewability "
     "showed no measurable effect on rent, so choose on those features freely.", before=2)

heading("How to Recognize a Bargain")
para(f"Price a listing with the model and compare the result with the asking rent. An asking rent more than about {k(rm)} a year below "
     f"the prediction beats roughly five of six comparable leases and is worth pursuing; more than {k(2*rm)} below is exceptional, "
     f"so check for hidden problems first.")

heading("The Property Now Available")
a = A["row"]; sqft = a["SqftLease"]; pred_tot = A["fit"] * sqft; diff = a["RentTotal"] - pred_tot; pct = diff / pred_tot * 100
loT, hiT = A["lo"] * sqft, A["hi"] * sqft
locname = {"CITY": "city-center", "SUBNEW": "newer-suburb", "SUBOLD": "older-suburb"}[a["Location"]]
if a["RentTotal"] < loT: verdict = "an exceptionally good deal, priced below the range in which nearly all comparable leases fall; confirm there is no hidden problem with the space"
elif diff < -rm * sqft: verdict = "a good deal, clearly below what the market normally charges for this kind of space"
elif diff < 0: verdict = "slightly below the market price, but within the normal variation between similar leases, so not a clear bargain"
elif diff <= rm * sqft: verdict = "slightly above the market price, within the normal variation between similar leases; there is room to negotiate"
elif a["RentTotal"] <= hiT: verdict = "a poor deal, clearly above what the market normally charges for this kind of space"
else: verdict = "a bad deal, priced above the range in which nearly all comparable leases fall"
para(f"The available {sqft:,.0f}-square-foot {locname} space is offered at **{money(a['RentTotal'])} per year**. "
     f"The model prices a space with its features at **{money(round(pred_tot,-3))}**, with nearly all comparable leases between "
     f"{money(round(loT,-3))} and {money(round(hiT,-3))}. The asking rent is therefore **{money(round(abs(diff),-3))} per year "
     f"({abs(pct):.0f}%) {'below' if diff<0 else 'above'} the predicted rent**. This is {verdict}."
     + (f" The building is only {a['Occupancy']*100:.0f}% occupied, which normally means a lower rent, so you are in a strong position to negotiate; "
        f"I would not sign above roughly {money(round(pred_tot,-4))}." if diff > 0 and a['Occupancy'] < 0.7 else ""))
para("Estimates assume the flat market continues and exclude scheduled rent increases.", size=12, color=GREY, italic=True, before=2)


# ------------------------------------------------------------------ PART TWO
name_line(after=0).paragraph_format.page_break_before = True
para("Part Two: Technical Summary", size=12, bold=True, color=NAVY, after=3)
S = 12
r158 = R["row158"]; fx = R["fixed"]; stp = R["steps"]; scr = R["screen"]; cm = R["corr_misc"]
heading("1. Data, Response and Cleaning", before=2)
para("The response is rent per square foot, RentSqft = RentTotal/SqftLease. Errors in total rent grow with the size of the lease (heteroskedasticity); "
     "dividing by square feet makes them roughly constant. Starting from Rent = fixed cost + (marginal cost per sq ft) × Sqft and dividing by Sqft, "
     "the slope on InvSqft = 1/SqftLease estimates the fixed cost of a lease in dollars and the intercept estimates the marginal cost per square foot. "
     "ParkSqft = Parking/SqftLease is scaled the same way, so its slope is the annual dollar cost of one parking space. "
     "Three of the 225 leases were removed before fitting (data rows of data_402.txt), leaving n = 222:", size=S, after=2)
bullet("**Row 54:** RentTotal of $20.75 million on 27,161 sq ft ($764/sq ft, against a maximum of $56 elsewhere); a recording error.", size=S)
bullet("**Row 197:** negative RentTotal (−$345,076); a recording error.", size=S)
bullet(f"**Row 158:** a {r158['sqft']:.0f} sq ft lease; the next smallest is {r158['min_sqft_other']:,.0f} sq ft. Its 1/SqftLease is more than five times the largest value elsewhere, "
       f"which gives it very high leverage, and it is irrelevant to a 50,000 sq ft tenant. Keeping it changes no conclusion (Section 6).", size=S)

heading("2. Final Model")
eq = para("", after=3)
for i, (tok, sub) in enumerate([("RentSqft = β", "0"), (" + β", "1"), ("·InvSqft + β", "2"), ("·SubNew + β", "3"), ("·SubOld + β", "4"),
                                ("·InvSqft×SubNew + β", "5"), ("·InvSqft×SubOld + β", "6"), ("·ParkSqft + β", "7"), ("·LeaseLen + β", "8"),
                                ("·log(1+Renovation) + β", "9"), ("·Wiring + β", "10"), ("·Wiring×log(1+Renovation) + β", "11"),
                                ("·Occupancy + β", "12"), ("·Restaurant + ε", "")]):
    r = eq.add_run(tok); r.italic = True          # subscripts are ordinary digits set as subscript, so they stay in the body font
    if sub: r2 = eq.add_run(sub); r2.italic = True; r2.font.subscript = True
names = [("Intercept", "Intercept (city center)"), ("InvSqft", "InvSqft (fixed cost, city)"), (SN, "SubNew (new suburb)"), (SO, "SubOld (old suburb)"),
         ("InvSqft:" + SN, "InvSqft × SubNew"), ("InvSqft:" + SO, "InvSqft × SubOld"), ("ParkSqft", "ParkSqft (spaces/sq ft)"),
         ("LeaseLen", "LeaseLen (years)"), ("LogReno", "log(1 + Renovation)"), ("Wiring[T.YES]", "Wiring = Yes"),
         ("Wiring[T.YES]:LogReno", "Wiring × log(1 + Renovation)"), ("Occupancy", "Occupancy (0 to 1)"), ("Restaurant[T.YES]", "Restaurant = Yes")]
def fmt(x): return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.2f}"
def pf(p): return "<0.0001" if p < 1e-4 else f"{p:.4f}"
def fm(x, big): return (f"{x:,.0f}" if big else f"{x:.2f}").replace("-", "−")
rows = [[lab, fm(co[n]["b"], B_), fm(co[n]["se"], B_), fm(co[n]["t"], False), pf(co[n]["p"]), f"{fm(co[n]['lo'], B_)} to {fm(co[n]['hi'], B_)}"]
        for n, lab in names for B_ in [abs(co[n]["b"]) >= 100]]
table(["Term", "Estimate", "Std. error", "t ratio", "p-value", "95% CI"], rows, [2.2, 0.85, 0.95, 0.7, 0.8, 1.5], align=["l"] + ["r"] * 5)
caption(f"Table 1. Least-squares fit, response RentSqft ($/sq ft per year). n = {R['n']}; R² = {R['r2']:.3f}; adjusted R² = {R['adjr2']:.3f}; "
        f"RMSE = ${rm:.2f}/sq ft; p-value of the regression < 0.0001. 95% CI = estimate ± 2 SE. "
        f"Converted back to total rent, the predictions give R² = {R['r2_total']:.3f}.")

heading("3. Modeling Choices")
bullet(f"**Fixed costs differ by location (InvSqft × Location).** The fixed cost of a lease is ${fx['CITY'][0]:,.0f} in the city (95% CI {fx['CITY'][1]:,.0f} to {fx['CITY'][2]:,.0f}) "
       f"but only ${fx['SUBNEW'][0]:,.0f} in the new suburb and ${fx['SUBOLD'][0]:,.0f} in the old suburb. Both interaction terms are significant, and adjusted R² rises from "
       f"{stp['no_fixed_by_loc']['adjr2']:.3f} to {R['adjr2']:.3f}. The main effects stay in the model with the interaction.", size=S)
bullet(f"**Renovation enters as log(1 + years)**; the 1 is added because some buildings were renovated this year and log 0 is undefined. The renovation premium shows diminishing returns: it falls quickly and then flattens. "
       f"Replacing a linear term with the log raised adjusted R² from {stp['linear_reno']['adjr2']:.3f} to {stp['log_reno']['adjr2']:.3f}, and the residuals show no remaining curve (Figure 1D).", size=S)
bullet(f"**Wiring × renovation interaction** ({pv(R['p_inter']['Wiring:LogReno'])}; adjusted R² {stp['log_reno']['adjr2']:.3f} to {R['adjr2']:.3f}). New wiring earns a premium only in recently renovated space: "
       f"${w0[0]:.2f}/sq ft at 0 years, ${w5[0]:.2f} at 5 years (95% CI {w5[1]:.2f} to {w5[2]:.2f}), and not different from zero at 10 years "
       f"(−{abs(R['wiring_prem']['10'][0]):.2f}; CI −{abs(R['wiring_prem']['10'][1]):.2f} to {R['wiring_prem']['10'][2]:.2f}). "
       f"These come from refitting the same model with log renovation measured from 5 and 10 years. Only {R['n_wired_old']} wired buildings were renovated more than 10 years ago, so the model should not be extrapolated beyond that.", size=S)
ao = R["add_one"]; best = min((v, kk) for kk, v in ao.items())
bullet(f"**Variables left out (stepwise regression).** Backward stepwise at the 0.05 level, starting from every candidate predictor, removes Exercise, Age, DistCity, DistAirp, DriveAirp, "
       f"DistHosp, FloorsBldg, SqftFloor, Elevators, FloorLease, Renewable and FirmType. None is significant when added back to the final model (smallest p = {best[0]:.2f}, {best[1]}), "
       f"and adjusted R² falls to {R['full_adjr2']:.3f} with all of them included, so by Occam's razor they are omitted. Exercise (p = {ao['Exercise']:.2f}) is collinear with Restaurant: "
       f"{cm['exer_with_rest']} of the {cm['exer_n']} buildings with a fitness center also have a restaurant. Age is correlated with Renovation (r = {cm['Age_Reno']:.2f}), and Location absorbs the distance variables.", size=S)
bullet(f"**ParkSqft is retained** at p = {co['ParkSqft']['p']:.3f}. Stepwise would drop it at 0.05, but parking was expected to matter and the client asked for its cost, "
       f"so a 0.10 threshold is reasonable. Its margin of error is large (± ${2*se('ParkSqft'):,.0f} per space).", size=S)
pl, pw = scr["Loc_x_Lease"]["p"], scr["Wiring_x_Loc"]["p"]
bullet(f"**Data-mining caution.** About twenty further interaction and squared terms were tried. Location × LeaseLen (p = {pl[0]:.2f} and {pl[1]:.2f} for its two coefficients) and "
       f"Wiring × Location (p = {pw[0]:.2f} and {pw[1]:.2f}) each raised adjusted R² by about 0.005 to 0.006, but with that many tests some small p-values are expected by chance, "
       f"so they were left out to avoid overfitting. A log(RentSqft) response fit no better (R² {R['log_y']['r2_back']:.3f} against {R['r2']:.3f} after reversing the transformation).", size=S)

heading("4. Diagnostics")
doc.add_picture(f"{work}/diag.png", width=Inches(6.8)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.paragraphs[-1].paragraph_format.space_after = Pt(0)
caption("Figure 1. (A) Actual against predicted rent. (B) Residuals against predicted rent. (C) Histogram of the residuals. "
        "(D) Residuals against years since renovation, by wiring status.")
sd = R["sd_loc"]; tc = R["top_corr"][0]
para(f"**Linearity.** The residuals show no curve against predicted rent (1B) or against years since renovation (1D). "
     f"**Normal errors.** The histogram of residuals is bell-shaped (1C): {R['within1']*100:.0f}% of residuals lie within 1 RMSE of zero and {R['within2']*100:.0f}% within 2 RMSE, "
     f"close to the 68% and 95% of the empirical rule, which supports predicted rent ± 2 RMSE as a 95% prediction interval. "
     f"**Identically distributed errors.** The spread of the residuals is roughly constant across predicted rent (1B). It differs slightly by location (residual SD ${sd['CITY']:.2f} in the city, "
     f"${sd['SUBNEW']:.2f} in the new suburb, ${sd['SUBOLD']:.2f} in the old suburb), so the interval is slightly narrow for old-suburb space. "
     f"**Outliers.** After cleaning, {R['n_gt3']} of {R['n']} residuals is more than 3 RMSE from zero and none is more than 4; refitting without the three largest residuals changes no conclusion. "
     f"**Collinearity.** The largest correlation between predictors is InvSqft with ParkSqft (r = {tc[2]:.2f}), which widens the margin of error for parking. "
     "**Independence.** The leases are separate properties with no time order in the file; several leases in one building would be the main threat.", size=S)

heading("5. Scenarios for the Client's Space")
rows = []
for loc, lab in [("CITY", "City center"), ("SUBNEW", "New suburb"), ("SUBOLD", "Old suburb")]:
    for L in [3, 10]:
        for amn, al in [("NO", "No"), ("YES", "Yes")]:
            s = scen[(loc, L, amn)]
            rows.append([lab, f"{L} yr", al, f"{s['fit']:.2f}", f"{s['lo']:.2f} to {s['hi']:.2f}", f"{s['fit']*SQ/1e6:.2f}", f"{s['lo']*SQ/1e6:.2f} to {s['hi']*SQ/1e6:.2f}"])
table(["Location", "Lease", "Restaurant", "$/sq ft", "Interval", "$M/year", "Interval ($M)"], rows,
      [1.05, 0.6, 1.1, 0.8, 1.25, 0.8, 1.3], align=["l", "l", "l", "r", "r", "r", "r"])
caption(f"Table 2. Predictions for 50,000 sq ft with new wiring, renovated 5 years ago, occupancy {R['base']['Occupancy']:.2f} (sample median) and no included parking. "
        f"Intervals are 95% prediction intervals (predicted ± 2 RMSE).")

heading("6. Evaluation of the Available Property")
gap = a["RentTotal"] / sqft - A["fit"]
extr = [nm for nm in ["SqftLease", "Renovation", "LeaseLen", "Occupancy", "Parking"] if not (A[nm + "_rng"][0] <= a[nm] <= A[nm + "_rng"][1])]
para(f"Inputs: {sqft:,.0f} sq ft; {a['Location']}; lease {a['LeaseLen']:.0f} years; renovated {a['Renovation']:.0f} years ago; Wiring {a['Wiring']}; "
     f"occupancy {a['Occupancy']:.2f}; Restaurant {a['Restaurant']}; {a['Parking']:.0f} parking spaces. "
     "The property was not used in fitting.", size=S, after=3)
table(["", "$/sq ft", "Annual rent"],
      [["Asking rent", f"{a['RentTotal']/sqft:.2f}", money(a["RentTotal"])],
       ["Predicted rent", f"{A['fit']:.2f}", money(pred_tot)],
       ["95% prediction interval (± 2 RMSE)", f"{A['lo']:.2f} to {A['hi']:.2f}", f"{money(A['lo']*sqft)} to {money(A['hi']*sqft)}"],
       ["Asking minus predicted", f"{gap:+.2f}".replace("-", "−"), f"{'−' if diff<0 else '+'}{money(abs(diff))} ({diff/pred_tot*100:+.1f}%)"]],
      [2.9, 1.4, 2.6], align=["l", "r", "r"], bold_rows=(3,))
caption("Table 3. Asking rent of the available property against the model prediction.")
inside = A["lo"] <= a["RentTotal"] / sqft <= A["hi"]
para(f"The asking rent is ${abs(gap):.2f}/sq ft {'below' if gap<0 else 'above'} the predicted value, {abs(gap)/rm:.1f} times the RMSE, and "
     f"{'inside' if inside else 'outside'} the 95% prediction interval. "
     + ("All inputs lie within the range of the historical data, so the model is not extrapolating." if not extr else "Caution, extrapolation in: " + ", ".join(extr) + ".")
     + f" The verdict does not depend on the modeling choices above: with linear renovation, without either interaction, with Location × LeaseLen or Wiring × Location added, "
       f"with Exercise added, without ParkSqft, or with row 158 kept, the prediction stays between ${A['alt_rng'][0]:.2f} and ${A['alt_rng'][1]:.2f}/sq ft "
       f"and the asking rent is more than 2 RMSE above it in every case.", size=S)
heading("References")
wc = para("", after=0)
add(wc, "Anthropic. (2026). ")
add(wc, "Claude Code", italic=True)
add(wc, " [Large language model]. https://claude.ai/code")
wc.paragraph_format.left_indent = Inches(0.5); wc.paragraph_format.first_line_indent = Inches(-0.5)
para("Use of AI: Claude Code was used to run the regression analysis, produce the tables and figure, and draft both parts of this report.", before=4, after=0)
doc.save(outpath)
