"""Build ../index.en.html — English mirror of build_page.py (same results.json,
same slide order). If you change a slide in build_page.py, change it here too.
Run:  python build_page_en.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
r = json.load(open(os.path.join(ROOT, "data", "results.json"), encoding="utf-8"))
CSS = open(os.path.join(HERE, "template", "base.css"), encoding="utf-8").read()
JS = open(os.path.join(HERE, "template", "base_en.js"), encoding="utf-8").read()
LANGCSS = open(os.path.join(HERE, "template", "lang.css"), encoding="utf-8").read()
A, B, R = r["NIR-A"], r["NIR-B"], r["RAMAN"]
RR, RN, RH = R["ratio"], R["no_IS"], R["raw_height"]
P = r["plot"]

def f(x, n=2):
    return f"{x:.{n}f}"

# ------------------------------------------------------------------ charts
def xy(xs, ys, step=1):
    return [{"x": x, "y": y} for x, y in list(zip(xs, ys))[::step]]

COL = {"blue": "#1f6feb", "orange": "#d9822b", "green": "#1f9d6b", "red": "#d94f4f",
       "purple": "#7b5cd6", "grey": "#8493ad"}
charts = {}
def diff(wl, sp, sid, cut=None):
    out = []
    for x, a, b0 in zip(wl, sp[sid], sp["STD-00"]):
        if cut and cut[0] <= x <= cut[1]:
            if not out or out[-1]["y"] is not None:
                out.append({"x": x, "y": None})
            continue
        out.append({"x": x, "y": round(a - b0, 4)})
    return out
for key, wl, cut in (("nirA", P["nirA_wl"], None), ("nirB", P["nirB_wl"], (1870, 2010))):
    sp = P[key]
    charts[key] = dict(xy=True, xTitle="Wavelength (nm)", yTitle="ΔA (minus 0 % water)", zero=False,
                       xmin=wl[0], xmax=wl[-1],
                       datasets=[dict(label="10 % − 0 %", data=diff(wl, sp, "STD-10", cut), color=COL["orange"]),
                                 dict(label="20 % − 0 %", data=diff(wl, sp, "STD-20", cut), color=COL["red"]),
                                 dict(label="Plum wine − 0 % (12 % ethanol + 15 % sugar)", data=diff(wl, sp, "UME", cut), color=COL["green"], dash=[5, 4])])
rs = P["rs"]
charts["raman"] = dict(xy=True, xTitle="Raman shift (cm⁻¹)", yTitle="Intensity (dark-subtracted counts)", zero=False,
                       xmin=200, xmax=1800,
                       datasets=[dict(label="0 % (water + internal standard only)", data=xy(rs, P["raman"]["STD-00"], 2), color=COL["blue"]),
                                 dict(label="10 %", data=xy(rs, P["raman"]["STD-10"], 2), color=COL["orange"]),
                                 dict(label="20 %", data=xy(rs, P["raman"]["STD-20"], 2), color=COL["red"])])
charts["ramanfl"] = dict(xy=True, xTitle="Raman shift (cm⁻¹)", yTitle="Intensity (counts)", zero=False,
                         xmin=200, xmax=1800,
                         datasets=[dict(label="Beer: degassed, not distilled (fluorescence background)", data=xy(rs, P["raman"]["BEER-raw"], 2), color=COL["orange"]),
                                   dict(label="Same beer: distilled, made back up to volume", data=xy(rs, P["raman"]["BEER-dist"], 2), color=COL["purple"])])
pts = RR["points"]
charts["ramancal"] = dict(xy=True, xTitle="Ethanol (% v/v, before adding the internal standard)", yTitle="Area ratio A₈₈₀ / A₉₈₁", zero=True,
                          xmin=0, xmax=20,
                          datasets=[dict(label="Calibration standards (3 scans each)", data=[{"x": p[0], "y": p[1]} for p in pts],
                                         color=COL["blue"], line=False, pr=4),
                                    dict(label=f"y = {RR['slope']:.4f}x {'−' if RR['intercept'] < 0 else '+'} {abs(RR['intercept']):.4f} (R² = {RR['r2']:.4f})",
                                         data=[{"x": 0, "y": RR["intercept"]}, {"x": 20, "y": RR["slope"] * 20 + RR["intercept"]}],
                                         color=COL["orange"], pr=0)])
lv = list(range(1, 11))
for key, M in (("cvA", A), ("cvB", B)):
    charts[key] = dict(type="line", labels=[str(i) for i in lv], yTitle="RMSE (% v/v; x-axis: number of LVs)", zero=True,
                       datasets=[dict(label="RMSEC (calibration set tests itself)", data=M["rmsec_curve"], color=COL["blue"]),
                                 dict(label="RMSECV (cross-validation grouped by sample_id)", data=M["pre"]["raw"]["rmsecv"], color=COL["orange"])])
def vip_line(M):
    vx, vv = M["vip"]["wl"], M["vip"]["vip"]
    pts = []
    for i, (x, v) in enumerate(zip(vx, vv)):
        if i and x - vx[i - 1] > 15:
            pts.append({"x": (x + vx[i - 1]) / 2, "y": None})
        pts.append({"x": x, "y": v})
    return pts
charts["vip"] = dict(xy=True, xTitle="Wavelength (nm) (NIR-B 1870–2010 nm excluded)", yTitle="VIP", zero=True, xmin=900, xmax=2150,
                     datasets=[dict(label=f"NIR-A ({A['lv']} LV)", data=vip_line(A), color=COL["blue"], pr=2),
                               dict(label=f"NIR-B ({B['lv']} LV)", data=vip_line(B), color=COL["orange"], pr=2),
                               dict(label="VIP = 1", data=[{"x": 900, "y": 1}, {"x": 2150, "y": 1}], color=COL["red"], pr=0, dash=[6, 4])])
test_ids = ["TST-05", "TST-13", "TST-17", "BEER-raw", "BEER-dist", "SAKE", "RICE", "KAOL-5x", "UME"]
names = {"TST-05": "TST-05", "TST-13": "TST-13", "TST-17": "TST-17", "BEER-raw": "Beer (raw)",
         "BEER-dist": "Beer (distilled)", "SAKE": "Sake", "RICE": "Rice wine", "KAOL-5x": "Kaoliang ÷5", "UME": "Plum wine★"}
def err(M, sid):
    return round(M[sid]["mean"] - M[sid]["ref"], 2)
charts["errbar"] = dict(type="bar", labels=[names[s] for s in test_ids], yTitle="Predicted − reference (% v/v)", zero=True,
                        datasets=[dict(label="Raman internal-standard area ratio", data=[err(RR["per"], s) for s in test_ids], color=COL["purple"]),
                                  dict(label=f"NIR-A PLS ({A['lv']} LV)", data=[err(A["per_sample"], s) for s in test_ids], color=COL["blue"]),
                                  dict(label=f"NIR-B PLS ({B['lv']} LV)", data=[err(B["per_sample"], s) for s in test_ids], color=COL["orange"])])

# ------------------------------------------------------------------ games
kaol_ratio = RR["slope"] * 11.6 + RR["intercept"]
NIRC, RAMC = "NIR trait / challenge", "Raman trait / challenge"
CFG = {"charts": charts,
  "bucket": {
    "g1": {"cats": [NIRC, RAMC],
           "items": [
             {"t": "A 1 °C temperature change shifts and reshapes the water O–H band", "c": NIRC},
             {"t": "With a 1 mm path the ~1940 nm band saturates and must be excluded", "c": NIRC},
             {"t": "A 0.4 % change in cuvette path or seating changes the water band", "c": NIRC},
             {"t": "Water is the strongest signal; ethanol hides beside the water band, so one wavelength is not enough", "c": NIRC},
             {"t": "Dark or hazy beer gives a broad fluorescence background", "c": RAMC},
             {"t": "Laser power or focus drift changes the absolute intensity of the whole spectrum", "c": RAMC},
             {"t": "Needs an internal standard (or a ratio) for stable quantification", "c": RAMC},
             {"t": "Laser goggles required; never point the probe at anyone", "c": RAMC}],
           "ok": "🎉 All correct! NIR problems mostly come from water (temperature, path length, saturation); Raman problems mostly come from the light source and fluorescence (intensity drift, background).",
           "tip": "Hint: water, temperature or path length → NIR; laser, fluorescence or absolute intensity → Raman."}},
  "mcq": {
    "g2": [
      {"q": "Why use a 785 nm laser for Raman instead of 532 nm?", "o": ["The Raman signal is stronger at 785 nm", "785 nm is much less likely to excite sample fluorescence", "785 nm lasers are cheaper", "Only 785 nm shows the 880 cm⁻¹ peak"], "a": 1,
       "e": "Pigments in beer and fruit wines fluoresce under visible light and bury the Raman peaks; near-IR 785 nm greatly reduces this. The cost: Raman intensity scales roughly as 1/λ⁴, so the signal is weaker than at 532 nm."},
      {"q": "Why is water the strongest signal in IR/NIR but weak in Raman?", "o": ["Water molecules are too small for Raman", "IR needs a change in dipole moment, Raman a change in polarizability; the O–H vibration changes the dipole a lot but the polarizability little", "The laser evaporates the water", "NIR light is more intense"], "a": 1,
       "e": "Different selection rules are the physical reason the two techniques are complementary. Raman suits organics in water; NIR must deal with the water bands."},
      {"q": "What is the main job of the Raman internal standard (Na₂SO₄, 981 cm⁻¹ in this lab)?", "o": ["Make the ethanol peak larger", "Cancel overall intensity changes from laser power, focus and cuvette position", "Remove the fluorescence background", "Stop the sample evaporating"], "a": 1,
       "e": f"The internal standard and ethanol are illuminated by the same laser, so their intensities move together and the ratio cancels the drift. In the simulation: RMSEP {RN['rmsep']:.2f} without it vs {RR['rmsep']:.2f} % v/v with the area ratio. Fluorescence is handled by baseline subtraction (or distillation)."},
      {"q": "The JCE paper used methanol (~1030–1050 cm⁻¹) as internal standard; this lab uses sulfate (981 cm⁻¹). The main spectroscopic reason?", "o": ["Sulfate is cheaper", "The methanol peak is too weak", "Methanol sits next to ethanol's 1052/1095 cm⁻¹ C–O bands, while 981 cm⁻¹ falls in a gap with no ethanol peaks", "Sulfate fluoresces"], "a": 2,
       "e": "A good internal standard does not overlap the analyte, is absent (or negligible) in the sample, is inert and safe. Na₂SO₄ is a food-grade additive with low toxicity and avoids methanol's toxicity — but it still needs a pilot run."},
      {"q": "Why exclude 1870–2010 nm before modelling NIR-B (1350–2150 nm)?", "o": ["There is no ethanol signal there", "It is the 1940 nm water band, saturated at 1 mm path — only noise and stray light remain", "It is the instrument's calibration region", "Sugar interferes there"], "a": 1,
       "e": "Same as the R14 / NeoSpectra case in W13: when absorbance is that high almost no light reaches the detector, so the reading carries no concentration information."},
      {"q": "Where is ethanol's C–H first overtone, and which instrument sees it best?", "o": ["~905 nm, NIR-A", "~1190 nm, NIR-A", "~1690–1760 nm, NIR-B", "~2400 nm, neither"], "a": 2,
       "e": "1190 nm is the second overtone (visible to NIR-A but weak); 905 nm is the third. NIR-A's 1700 nm is right at its edge where detector noise is largest; NIR-B sees 1690/1730/1760 nm fully."}],
    "g5": [
      {"q": "A distillery wants to monitor ethanol in clear rice wine every few minutes on the line, with no added reagents. Which method first?", "o": ["Raman + internal standard (needs Na₂SO₄)", "NIR-B + PLS (reagent-free, lowest RMSEP here)", "NIR-A at a single wavelength, 1190 nm", "Send everything to GC"], "a": 1,
       "e": f"NIR-B PLS has RMSEP {B['rmsep']:.2f} % v/v in the simulation and needs no reagents — but it needs temperature control and periodic checks against a reference method. Raman can also run on-line with a fibre probe, using a normalisation that needs no additive."},
      {"q": "A very dark stout gives a Raman spectrum that is all fluorescence; the 880 cm⁻¹ peak is invisible. Next step?", "o": ["Use the longest integration time", "Switch to a 532 nm laser", "Follow the JCE approach: distil, make back up to the original volume, then measure", "Calculate from the peak height anyway"], "a": 2,
       "e": "Distillation separates ethanol from pigments, sugars and proteins; making up to the original volume means no volume-loss correction. JCE also notes dark or hazy beers are hard even at 785 nm."},
      {"q": f"Plum wine (~15 % sugar) has T² = {B['domain']['UME']['t2']:.1f} in the NIR-B model (limit {B['domain']['t2lim']:.1f}) and is predicted at {B['per_sample']['UME']['mean']:.1f} %. How do you report it?", "o": ["The prediction is close to the label, so report it", "Flag it as outside the applicability domain; confirm with a reference method, or add high-sugar standards and rebuild", "Delete the sample", "Switch to SNV"], "a": 1,
       "e": "The calibration set only covers 0–6 % sugar, so plum wine is an extrapolation. Being close this time does not mean the next bottle will be — as in W14: flag and check, never silently use or delete."},
      {"q": "Kaoliang is labelled 58 %, but the calibration range is 0–20 %. The most sensible approach?", "o": ["Measure directly; the model will extrapolate", "Dilute 1:5 (5.00 mL to 25.00 mL), measure, multiply by 5", "Use only 1700 nm", "Add more internal standard"], "a": 1,
       "e": "Only predictions inside the calibration range (interpolation) are trustworthy. After dilution 11.6 % sits mid-range; remember the dilution factor also multiplies the error by 5."},
      {"q": f"Same Raman spectra: no internal standard RMSEP {RN['rmsep']:.2f}, internal-standard area ratio {RR['rmsep']:.2f}, raw 880 cm⁻¹ peak height {RH['rmsep']:.1f}. Why is peak height worst?", "o": ["Peak height is more sensitive than area", "Raw peak height includes the fluorescence background, so dark beer and plum wine are badly overestimated", "Peak height has no units", "Because no PLS was used"], "a": 1,
       "e": f"Raw peak height gives {RH['per']['BEER-raw']['mean']:.0f} % for the undistilled beer! Subtract the baseline, integrate, then divide by the internal standard — each step fixes one problem: baseline → fluorescence, internal standard → intensity drift."}]},
  "sort": {"g4": {"steps": [
      "Prepare ethanol × sugar standards (make up in 25 mL volumetric flasks)",
      "For every standard and drink: 8.00 mL + 2.00 mL 0.50 M Na₂SO₄, make up to 10 mL",
      "Warm up the instrument; take a dark scan; check laser power and integration time",
      "Scan each solution 3 times (re-seat the cuvette each time); save .csv",
      "Subtract the fluorescence / background baseline",
      "Integrate the 880 cm⁻¹ (ethanol) and 981 cm⁻¹ (sulfate) band areas",
      "Plot area ratio vs concentration: slope, intercept, R², LOD",
      "Convert samples to concentration, apply dilution factors, compare with labels"],
      "shuffle": [3, 0, 5, 1, 7, 2, 6, 4],
      "ok": "🎉 Perfect order! Treating standards and samples identically (same internal standard, same dilution) is what makes the internal-standard method valid.",
      "tip": "Hint: prepare first, then measure, then subtract the baseline, and only then compute ratios and concentrations."}},
  "calc": {"g3": {"answer": 58.0, "tol": 0.6,
      "ok": f"🎉 Correct! ({kaol_ratio:.4f} {'+' if RR['intercept'] < 0 else '−'} {abs(RR['intercept']):.4f}) ÷ {RR['slope']:.4f} ≈ 11.6 % (diluted), × 5 = 58.0 % v/v.",
      "bad": "Try again: first back-calculate the diluted concentration from the calibration line, then multiply by the 1:5 dilution factor.",
      "hint": "C(diluted) = (ratio − intercept) ÷ slope; original = C × 5. The 8 → 10 mL internal-standard dilution was applied to the standards too, so do not multiply by 1.25."}},
}

# ------------------------------------------------------------------ helpers
slides = []
def S(section, inner, attrs=""):
    slides.append(f'<section class="slide" data-section="{section}" {attrs}><div class="slide-inner">{inner}</div></section>')
def head(k, t):
    return f'<div class="kicker">{k}</div><h2 class="slide-title">{t}</h2>'
def card(cls, ic, ct, cb):
    return f'<div class="card {cls}"><div class="ic">{ic}</div><div class="ct">{ct}</div><div class="cb">{cb}</div></div>'
def chart(id_, cap="", h="52vh"):
    return (f'<div class="chartbox" style="height:{h}"><canvas id="chart_{id_}"></canvas></div>'
            + (f'<p class="cap">{cap}</p>' if cap else ""))
def link(href, txt):
    return f'<a class="no-nav" href="{href}" target="_blank" rel="noopener" style="color:var(--accent);font-weight:700">{txt}</a>'
def table(heads, rows, style=""):
    h = "".join(f"<th>{x}</th>" for x in heads)
    b = "".join("<tr>" + "".join(f'<td{" class=c" if i == 0 else ""}>{c}</td>' for i, c in enumerate(row)) + "</tr>" for row in rows)
    return f'<table class="cmp" style="{style}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'

SIM = "Teaching simulation (not measured data)"
W = "../"
JCE = "Boglaev, S. et al. <i>J. Chem. Educ.</i> 2026, doi:10.1021/acs.jchemed.6c00623"
H, F, ACT = "Hook", "Focus", "Act"

# 1 cover
S(H, f'''<div class="cover"><div class="kicker">Food Analysis Lab · WX elective</div>
<h1>Ethanol in Beverages <span style="color:var(--accent-2)">NIR × Raman</span></h1>
<div class="en">Two NIR Spectrometers vs. 785 nm Raman</div>
<div class="meta">Food Analysis Lab　·　4-hour session　·　three rotating stations: NIR-A 900–1700 nm / NIR-B 1350–2150 nm / Raman 785 nm<br>
IR vs Raman selection rules · internal standard · fluorescence and distillation · single wavelength vs PLS · applicability domain · method selection</div>
<div style="margin-top:24px"><span class="pill">Internal standard</span><span class="pill">PLS (W13)</span><span class="pill">VIP / T² (W14)</span><span class="pill">Method comparison</span><span class="pill">Orange ORX / Colab NBX</span></div></div>''', 'data-cover="1"')

# 2 hook
S(H, f'''<div style="text-align:center"><div class="kicker" style="justify-content:center">Before we start, one question</div>
<div class="hook">One bottle of beer, <span class="hi">three instruments</span>,<br>three answers — which do you trust?</div>
<div class="note" style="max-width:980px;margin:22px auto 0;text-align:left"><strong>Inspired by:</strong> {JCE} —
students quantified ethanol in beer by <strong>Raman (distillation + methanol internal standard)</strong> and <strong>ATR-IR (direct)</strong> and compared the two vibrational techniques.<br>
<strong>Our adaptation:</strong> we have no ATR-IR, but we do have <strong>two NIR instruments covering different ranges</strong> and a <strong>785 nm Raman</strong>.
Adding W13's PLS and W14's VIP and T² turns “one calibration line” into “<strong>three methods, one sample set, an honest comparison</strong>”.</div>
<p class="subtitle" style="max-width:980px;margin:14px auto 0"><strong>Today's task:</strong> prepare ethanol × sugar standards, rotate through three stations, model Raman with an internal standard and NIR with PLS,
then compare RMSEP on the same test samples and write down “which instrument for which situation”.</p></div>''')

# 3 objectives
S(H, head("Learning objectives", "By the end of this session you should be able to…") + '''<div class="grid2" style="margin-top:14px"><ul class="clean">
<li>Use selection rules (dipole moment vs polarizability) to explain why IR/NIR and Raman are complementary, and the role of water in each</li>
<li>Name ethanol's bands on each instrument: 1190, 1690–1760, 2080 nm; 880, 1052, 1095 cm⁻¹</li>
<li>Explain what the 785 nm laser, baseline subtraction and distillation each do against fluorescence</li>
<li>Build a Raman calibration with an internal standard, report R² and LOD, and apply dilution factors</li></ul><ul class="clean">
<li>Explain why single-wavelength NIR fails and PLS is needed (temperature, path length, sugar)</li>
<li>Choose LVs by grouped cross-validation and check VIP against chemistry (W13, W14 review)</li>
<li>Use T² to decide whether a sample (plum wine, undistilled beer) is outside the applicability domain</li>
<li>Choose a method for a situation from accuracy, speed, sample preparation and interferences</li></ul></div>
<p class="cap" style="text-align:left;margin-top:10px">Every number on these slides comes from this lab's <b>''' + SIM + '''</b> (Colab NBX and Orange ORX read the same CSV files). Once the class has measured its own spectra, rerun the same workflow.</p>''')

# 4 JCE vs ours
S(H, head("From paper to lab", "JCE original vs this adaptation") + table(
    ["", "JCE original (FSU, 2 × 3 h)", "This lab (4 h, three rotating stations)"],
    [["Instruments", "Raman (785 nm fibre probe) + ATR-FTIR", "<b>NIR-A</b> 900–1700 nm, <b>NIR-B</b> 1350–2150 nm, <b>Raman</b> 785 nm"],
     ["Standards", "Ethanol 1, 3, 5, 10, 20 % v/v (10 mL flasks)", "Ethanol 0–20 % × sugar 0/3/6 % w/v: 13 calibration + 3 test"],
     ["Samples", "Three pale beers from a local brewery", "Beer (raw / distilled), sake, rice wine, kaoliang (diluted), plum wine (high sugar, domain test)"],
     ["Raman internal standard", "Methanol (~1050 cm⁻¹)", "<b>Na₂SO₄</b> (981 cm⁻¹): low toxicity, no overlap with ethanol (pilot run required)"],
     ["Sample treatment", "Distil before Raman; IR direct", "Degas; TA demonstrates distilling one beer and making it back up to volume; kaoliang diluted 1:5"],
     ["Data analysis", "Single-peak intensity calibration (Excel)", "Raman area ratio; NIR single wavelength → <b>PLS</b>, VIP, T² (W13–W14)"],
     ["Assessment", "Lab report, presentation, questionnaire", "Model report card + three-method comparison + scenario decisions"]], "margin-top:8px;font-size:.82rem")
  + '<p class="cap" style="text-align:left">In the JCE assessment, students were weakest at “differentiating IR and Raman from physical principles” (52 %) — so the next slide makes the principle explicit.</p>')

# 5 principle
S(F, head("Principle", "Both measure molecular vibrations — with different <span class='hi'>selection rules</span>") + '<div class="grid3" style="margin-top:14px">'
  + card("b", "🌡️", "IR / NIR: absorption", "A vibration absorbs only if the <strong>dipole moment changes</strong>. O–H is very polar → <strong>water is the strongest signal</strong>. NIR measures overtones and combinations (10–100× weaker than mid-IR), so a 1 mm cuvette works for liquids.")
  + card("a", "✨", "Raman: scattering", "A vibration scatters only if the <strong>polarizability changes</strong>. C–C and C–O skeletal modes are strong, <strong>water is weak</strong> → ethanol's 880 cm⁻¹ peak is clear in water, and glass barely interferes.")
  + card("g", "⚖️", "Hence complementary", "NIR: reagent-free, fast, robust — but water, temperature and path length must be handled → <strong>PLS</strong>.<br>Raman: narrow, selective peaks — but unstable absolute intensity and fluorescence → <strong>internal standard + baseline</strong>.")
  + '</div><div class="note" style="margin-top:14px"><strong>The 785 nm trade-off:</strong> Raman intensity scales roughly as 1/λ⁴, so longer wavelengths give weaker signal; but visible (532 nm) light excites <strong>fluorescence</strong> from beer and fruit-wine pigments that can be thousands of times stronger than Raman. 785 nm “gives up a little signal to lose most of the fluorescence”.</div>')

# 6 instruments
S(F, head("Your three instruments", "<span class='hi'>Where</span> ethanol shows up on each instrument") + table(
    ["Instrument", "Range", "Ethanol bands", "Water / interferences", "Watch out"],
    [["NIR-A", "900–1700 nm", "C–H 3rd overtone ≈905, <b>2nd overtone ≈1190</b>, 1st overtone from 1690 (at the edge)", "Water 970, 1190, <b>1450 nm</b> (strong)", "Weak signal; detector noisiest near 1700 nm"],
     ["NIR-B", "1350–2150 nm", "<b>C–H 1st overtone 1690 / 1730 / 1760</b>, O–H combination ≈2080", "Water 1450, <b>1940 nm (saturated)</b>; sugar ≈2080–2100", "Exclude 1870–2010 nm before modelling"],
     ["Raman", "200–1800 cm⁻¹", "<b>880</b> (C–C–O sym. stretch), 1052, 1095 (C–O), 1454 (CH₂/CH₃ bend), 433", "Water 1640 (weak); sugar ≈830–1130; <b>fluorescence</b>", "Internal standard SO₄²⁻ 981 cm⁻¹"]], "margin-top:8px;font-size:.84rem")
  + f'<p class="cap" style="text-align:left">Overtones: see {link(W+"w10_spectro_calib/index.en.html","W10 overtones ↗")}. Positions are typical literature values — trust your own measured spectra.</p>')

# 7 NIR spectra
S(F, head("Data · NIR difference spectra", "After subtracting pure water: <span class='hi'>water bands go negative</span>, C–H bands appear") + '<div class="grid2" style="margin-top:6px"><div>'
  + chart("nirA", "NIR-A 900–1700 nm", "44vh") + '</div><div>' + chart("nirB", "NIR-B 1350–2150 nm (1870–2010 nm saturated, not drawn)", "44vh") + '</div></div>'
  + f'<p class="cap">{SIM}: 1 mm quartz cuvette, mean of 3 scans. The raw spectra are dominated by water (1450 nm A ≈ 1.3, 1940 nm saturated), so we plot “sample − 0 % water”. Ethanol displaces water → 1450 nm goes <strong>negative</strong>; NIR-B shows the 1690–1760 nm C–H band clearly, NIR-A only a small 1190 nm peak and the 1700 nm edge. Dashed green = plum wine: sugar also absorbs near 1440 and 2080 nm with a shape like ethanol\'s — that is how a single wavelength gets fooled.</p>', 'data-chart="nirA,nirB"')

# 8 Raman spectra
S(F, head("Data · Raman spectra", "880 cm⁻¹ grows with ethanol; the 981 cm⁻¹ internal standard <span class='hi'>stays put</span>") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("raman", "", "50vh") + '</div><div><ul class="clean">'
  + '<li><strong>880 cm⁻¹</strong>: ethanol\'s strongest, most isolated peak — used for quantification</li>'
  + '<li><strong>1052 / 1095 cm⁻¹</strong>: ethanol C–O bands — JCE\'s methanol internal standard (≈1030–1050) sits right here</li>'
  + '<li><strong>981 cm⁻¹</strong>: sulfate ν₁, the same amount (0.10 M) in every solution, so its height should not change</li>'
  + '<li>Water gives only a weak, broad 1640 cm⁻¹ band — the opposite of NIR</li></ul>'
  + f'<p class="cap" style="text-align:left">{SIM}; dark-subtracted counts.</p></div></div>', 'data-chart="raman"')

# 9 fluorescence
S(F, head("Fluorescence and distillation", "Undistilled beer: the peaks are there, but <span class='hi'>sitting on fluorescence</span>") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("ramanfl", "", "50vh") + '</div><div>'
  + card("a", "🍺", "Where it comes from", "Malt pigments and plum-wine pigments and polyphenols are excited by the laser and emit a broad, smooth background far wider than the Raman peaks; darker means worse.")
  + '<div style="height:10px"></div>'
  + card("b", "⚗️", "Two fixes", "<strong>Baseline subtraction</strong>: draw a line between points on either side of the peak, subtract, integrate (today's approach).<br><strong>Distillation</strong>: the JCE approach separates ethanol from pigments and sugar; <strong>making up to the original volume</strong> avoids a volume-loss correction.")
  + f'<p class="cap" style="text-align:left">{SIM}. JCE also reports that stouts and hazy IPAs are hard even at 785 nm.</p></div></div>', 'data-chart="ramanfl"')

# 10 internal standard
S(F, head("Internal standard", "Why divide by 981 cm⁻¹? To cancel <span class='hi'>intensity drift</span>") + '<div class="grid2" style="margin-top:10px"><div>'
  + '<div class="eq">ratio = <span class="frac"><b>A₈₈₀ (ethanol)</b><span>A₉₈₁ (SO₄²⁻)</span></span> ∝ C<sub>ethanol</sub></div>'
  + '<ul class="clean" style="margin-top:12px"><li>When laser power, focus depth or cuvette position change, <strong>all peaks grow or shrink together</strong></li>'
  + '<li>The internal standard and ethanol see the same laser → take the ratio and the common change cancels</li>'
  + '<li>Requirement: <strong>treat standards and samples identically</strong> — every one gets 8.00 mL + 2.00 mL 0.50 M Na₂SO₄, made up to 10 mL</li></ul></div><div>'
  + table(["Raman calculation", "RMSEP (% v/v)", "Undistilled beer"],
          [["Raw 880 cm⁻¹ peak height", f(RH["rmsep"], 1), f"{RH['per']['BEER-raw']['mean']:.1f} % (label 4.5)"],
           ["Baseline-corrected area (no IS)", f(RN["rmsep"]), f"{RN['per']['BEER-raw']['mean']:.2f} %"],
           ["Baseline-corrected area ÷ IS area", f"<b>{f(RR['rmsep'])}</b>", f"<b>{RR['per']['BEER-raw']['mean']:.2f} %</b>"]], "font-size:.88rem")
  + f'<p class="cap" style="text-align:left">{SIM}: same spectra, same test set (3 test standards + 5 drinks, 3 scans each).</p></div></div>'
  + '<div class="note" style="margin-top:12px"><strong>Why not JCE\'s methanol?</strong> ① Methanol is acutely toxic — a food lab should avoid it where possible; ② its C–O peak (≈1030–1050 cm⁻¹) is next to ethanol\'s 1052/1095 cm⁻¹, so peak heights overlap. '
  + 'Na₂SO₄ is food-grade and 981 cm⁻¹ falls in ethanol\'s gap. <strong>This is our adaptation — have a TA pilot it with 3 standards before class</strong>: check the 981 peak is strong enough, nothing precipitates in 20 % ethanol, and the peak shape is constant.</div>')

# 11 design
S(F, head("Calibration design", "Vary ethanol × sugar together so the model learns to <span class='hi'>tell them apart</span>") + '<div class="grid2" style="margin-top:8px"><div>'
  + table(["ID", "Ethanol % v/v", "Sugar % w/v", "Role"],
          [["STD-00 … STD-20", "0, 2, 4 … 20 (11)", "0/3/6 rotated", "Calibration"],
           ["STD-00S, STD-20S", "0, 20", "6 (corner points)", "Calibration"],
           ["TST-05, 13, 17", "5, 13, 17", "3, 0, 6", "Test"],
           ["Beer, sake, rice wine, kaoliang ÷5", "Label value", "—", "Test"],
           ["Plum wine", "Label 12", "≈15 (out of range)", "Domain check"]], "font-size:.86rem")
  + '</div><div><ul class="clean">'
  + '<li><strong>Why add sugar?</strong> Beer has residual sugars and dextrins, sake has sugar; their O–H and C–H bands overlap ethanol\'s. With only ethanol + water in the calibration, the model would mistake sugar for ethanol</li>'
  + '<li>Sugar is <strong>deliberately not in step with ethanol</strong> (rotated), otherwise the two are collinear and inseparable</li>'
  + '<li>0 % and 20 % stay in calibration; test standards sit <strong>inside</strong> the range (interpolation)</li>'
  + '<li>The 3 scans of one solution share a sample_id; cross-validation removes them <strong>together</strong> (W13)</li></ul>'
  + '<div class="note" style="font-size:.88rem"><strong>% v/v is not additive:</strong> ethanol + water shrinks on mixing. Pipette absolute ethanol into the volumetric flask and <strong>fill to the mark with water last</strong> — the reason JCE insists on volumetric flasks. Alcohol content is defined at 20 °C; prepare and measure at 20–25 °C.</div></div></div>')

# 12 prep
S(F, head("Preparation and sample treatment", "Calculate volumes first, then pipette") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["25.00 mL standard", "Absolute ethanol", "30 % w/v sucrose stock"],
          [["10 % ethanol, 3 % sugar", "2.50 mL", "2.50 mL"],
           ["20 % ethanol, 6 % sugar", "5.00 mL", "5.00 mL"],
           ["5 % ethanol, 3 % sugar", "1.25 mL", "2.50 mL"]], "font-size:.88rem")
  + '<p class="cap" style="text-align:left">V = C × 25.00 ÷ 100 (ethanol); V = C × 25.00 ÷ 30 (sugar). Fill to the mark with deionised water and invert to mix.</p>'
  + '<ul class="clean"><li>16 standards for the whole class: <strong>each group prepares 3–4</strong>, clearly labelled and shared</li>'
  + '<li>TA prepares in advance: 0.50 M Na₂SO₄ (7.10 g / 100 mL) and 30 % w/v sucrose stock</li></ul></div><div><ul class="clean">'
  + '<li><strong>Degas</strong>: pour carbonated drinks into a beaker, sonicate 5–10 min or pour back and forth 10 times until bubbling stops — bubbles scatter NIR light and spoil Raman focus</li>'
  + '<li><strong>Kaoliang 1:5</strong>: 5.00 mL made up to 25.00 mL (58 % → 11.6 %); multiply the result by 5</li>'
  + '<li><strong>Raman internal standard</strong>: every standard and sample, 8.00 mL + 2.00 mL Na₂SO₄ stock, made up to 10.00 mL</li>'
  + '<li><strong>TA distillation demo</strong>: distil 100.0 mL beer, collect ≈70 mL, <strong>make back up</strong> in a 100 mL flask (official methods distil and then measure density to obtain alcohol content — a possible reference-value extension)</li>'
  + '<li>Opened, degassed beer grows yeast and mould within about a week (JCE) → <strong>prepare fresh each week</strong></li></ul></div></div>')

# 13 params
S(F, head("Measurement settings", "What to watch at <span class='hi'>each station</span>") + '<div class="grid3" style="margin-top:14px">'
  + card("b", "🔵", "NIR-A (900–1700 nm)", "1 mm quartz cuvette, <strong>transmission</strong> (confirm the configuration with your TA). Empty cuvette or air as reference. <strong>3 repacks</strong> per solution, each saved separately. Bring samples to room temperature and record it.")
  + card("a", "🟠", "NIR-B (1350–2150 nm)", "Same 1 mm path; 10 mm would saturate 1450 nm too. A <strong>flat-topped 1940 nm</strong> band is normal. Dry the cuvette walls — fingerprints and droplets shift the baseline.")
  + card("g", "🟣", "Raman 785 nm", "10 mm quartz cuvette or glass vial. Take a <strong>dark</strong> scan first; keep power and integration (e.g. 5 s × 2 averages) the same for everyone. 3 scans per solution, <strong>re-seating</strong> the cuvette each time.")
  + '</div><div class="note" style="margin-top:14px"><strong>At every station:</strong> <strong>randomise</strong> the measurement order (never 0 % → 20 % in sequence, or instrument drift becomes collinear with concentration). Every 30 min re-measure STD-10 as a <strong>check sample</strong> to catch drift.</div>')

# 14 schedule
S(F, head("4-hour schedule", "Lecture → preparation → three stations → modelling → comparison") + table(["Time", "Activity"], [
    ["0:00–0:35", "Lecture: selection rules, ethanol bands on the three instruments, internal standard, calibration design"],
    ["0:35–1:05", "Prepare standards (3–4 per group), degas samples, dilute kaoliang, add internal standard for Raman; TA distillation demo"],
    ["1:05–2:35", "Three rotations (30 min × 3): every group runs all three instruments; data pooled in a shared class spreadsheet"],
    ["2:35–3:30", "Analysis: Raman internal-standard calibration (Orange / Excel); NIR single wavelength vs PLS (Orange ORX)"],
    ["3:30–4:00", "Class summary: three-method comparison, applicability domain for plum wine and raw beer, scenario decisions"]], "margin-top:10px"))

# 15 rotation
S(F, head("Station rotation", "Each team measures <span class='hi'>one sample block</span>; together the class completes the data set") + table(
    ["Round", "NIR-A", "NIR-B", "Raman"],
    [["Round 1 (1:05–1:35)", "Team 1 · Block ①", "Team 2 · Block ②", "Team 3 · Block ③"],
     ["Round 2 (1:35–2:05)", "Team 3 · Block ②", "Team 1 · Block ③", "Team 2 · Block ①"],
     ["Round 3 (2:05–2:35)", "Team 2 · Block ③", "Team 3 · Block ①", "Team 1 · Block ②"]], "margin-top:8px")
  + '<div class="grid3" style="margin-top:12px">'
  + card("b", "①", "Block ① (7)", "STD-00, 02, 04, 06, 08, 00S, TST-05")
  + card("a", "②", "Block ② (8)", "STD-10, 12, 14, 16, 18, 20, 20S, TST-13")
  + card("g", "③", "Block ③ (7)", "TST-17, beer (raw), beer (distilled), sake, rice wine, kaoliang ÷5, plum wine")
  + '</div><p class="cap" style="text-align:left">One team = 1–2 groups. Latin-square layout: every instrument measures every block once, and every team runs every instrument once. Drawback: operator and block are linked — discuss possible operator effects in the report.</p>')

# 16 safety
S(F, head("Safety", "Laser, flammables, distillation — and <span class='hi'>no drinking in the lab</span>") + '<div class="grid2" style="margin-top:14px">'
  + card("a", "🔴", "785 nm laser (usually Class 3B — check the label)", "Near-IR is <strong>invisible</strong>, which makes it more dangerous. Wear <strong>laser goggles</strong> rated for the wavelength; switch off or close the shutter before moving the probe; never aim it at people or reflective surfaces.")
  + card("b", "🔥", "Ethanol and kaoliang are flammable", "Keep absolute ethanol and kaoliang away from flames and hot plates; the TA runs the distillation in a fume hood — the heating mantle is hot and the distillate volatile.")
  + card("g", "🧪", "Reagents and waste", "Na₂SO₄ has low toxicity; still wear gloves and goggles. If methanol is used as internal standard: <strong>acutely toxic</strong>, fume hood throughout. Collect concentrated ethanol waste as non-halogenated organic waste.")
  + card("a", "🚫", "Samples are reagents, not drinks", "No sample may be drunk or taken out of the lab; dispose of them as instructed by the TA.")
  + '</div>')

# 17 Raman calibration
S(F, head("Analysis ①: Raman internal-standard calibration", "Area ratio vs concentration: <span class='hi'>one straight line</span> is enough") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("ramancal", "", "50vh") + '</div><div>'
  + table(["Item", "Value"], [["Slope", f"{RR['slope']:.4f} /(% v/v)"], ["Intercept", f"{RR['intercept']:.4f}"], ["R²", f"{RR['r2']:.4f}"],
                              ["LOD (3.3 s<sub>y/x</sub> / slope)", f"{RR['lod']:.2f} % v/v"], ["RMSEP (test set)", f"{RR['rmsep']:.2f} % v/v"],
                              ["bias", f"{RR['bias']:+.2f} % v/v"]], "font-size:.9rem")
  + '<ul class="clean" style="margin-top:8px"><li>Integration: ethanol 862–902 cm⁻¹, sulfate 968–994 cm⁻¹, baseline from both sides</li>'
  + '<li>Orange ORX: <strong>SG smoothing (7 points)</strong> → <strong>Integrate Spectra</strong> (baseline between end points) → Feature Constructor (ratio) → Linear Regression; test-set RMSEP ≈ 0.32</li></ul>'
  + f'<p class="cap" style="text-align:left">{SIM}; 13 calibration standards × 3 scans.</p></div></div>', 'data-chart="ramancal"')

# 18 calc game
S(F, f'''<div class="game no-nav"><div class="game-head"><span class="tag a">Mini-game ①</span><span class="gt">Calculation: alcohol content of kaoliang</span><span class="score" id="g3score">Not answered</span></div>
<div class="game-q">Kaoliang is first diluted 1:5 (5.00 mL to 25.00 mL), then given the internal standard exactly like the standards. Measured area ratio: <b>{kaol_ratio:.4f}</b>. Calibration: ratio = {RR['slope']:.4f} × C {'−' if RR['intercept'] < 0 else '+'} {abs(RR['intercept']):.4f}. What is the alcohol content of the original spirit, in % v/v?</div>
<div class="btnrow"><input class="numin" id="g3in" type="number" step="0.1" placeholder="% v/v"><button class="btn" id="g3check">Check</button><button class="btn ghost" id="g3hint">Hint</button></div><div class="fb" id="g3fb"></div></div>''', 'data-game="g3"')

# 19 NIR univariate
uA, uB = A["univariate"], B["univariate"]
S(F, head("Analysis ②: NIR at a single wavelength", "One wavelength? <span class='hi'>Temperature, path length and sugar</span> will fool you") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["Method", "RMSEP", "Sake (15)", "Plum (12)"],
          [[f"NIR-A {uA['wl']:.0f} nm (C–H 2nd overtone)", f(uA["rmsep"]), f(uA["sake"], 1), f(uA["ume"], 1)],
           [f"NIR-B {uB['wl']:.0f} nm (C–H 1st overtone)", f(uB["rmsep"]), f(uB["sake"], 1), f(uB["ume"], 1)],
           [f"NIR-A PLS ({A['lv']} LV)", f"<b>{f(A['rmsep'])}</b>", f(A["per_sample"]["SAKE"]["mean"], 1), f(A["per_sample"]["UME"]["mean"], 1)],
           [f"NIR-B PLS ({B['lv']} LV)", f"<b>{f(B['rmsep'])}</b>", f(B["per_sample"]["SAKE"]["mean"], 1), f(B["per_sample"]["UME"]["mean"], 1)]], "font-size:.86rem")
  + f'<p class="cap" style="text-align:left">{SIM}; units % v/v; label values in brackets. Single wavelength = one band minus a nearby reference point, as in the W07 standard curve (A = mC + b).</p></div><div><ul class="clean">'
  + '<li><strong>NIR-A 1190 nm</strong>: the signal is only a few thousandths of an AU and overlaps the 1200 nm water band — noise and temperature swamp the ethanol</li>'
  + '<li><strong>NIR-B 1690 nm</strong>: much stronger, fine for a rough estimate; but plum-wine sugar also absorbs near 1720 nm → <strong>overestimate</strong></li>'
  + '<li>Every °C shifts the water O–H band, and every cuvette re-seat changes the path slightly — both change a single-wavelength reading</li>'
  + '<li>PLS looks at the whole spectrum and separates <strong>temperature, path length and sugar</strong> into their own LV directions — this is what W13 was for</li></ul></div></div>')

# 20 RMSECV
S(F, head("Analysis ③: choosing LVs for NIR PLS", "RMSECV curves for both instruments: <span class='hi'>NIR-B sits lower</span>") + '<div class="grid2" style="margin-top:6px"><div>'
  + chart("cvA", f"NIR-A: {A['lv']} LV, RMSECV {f(A['rmsecv'])}", "42vh") + '</div><div>'
  + chart("cvB", f"NIR-B: {B['lv']} LV, RMSECV {f(B['rmsecv'])}", "42vh") + '</div></div>'
  + f'<p class="cap">{SIM}; no preprocessing (raw), autoscaled (Orange PLS “Scale” default), cross-validation grouped by sample_id; chosen as “the fewest LVs within 5 % of the minimum”. '
  + 'More LVs than W13\'s acetic acid because there are more sources of variation: water, ethanol, sugar, temperature, path length, baseline offset, haze.</p>', 'data-chart="cvA,cvB"')

# 21 preprocessing
S(F, head("Preprocessing comparison", "This time <span class='hi'>SNV makes it worse</span> — don't copy W13 blindly") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["Preprocessing", "NIR-A: LV / RMSECV", "NIR-B: LV / RMSECV"],
          [[p, f"{A['pre'][p]['best']} / {f(A['pre'][p]['min'])}", f"{B['pre'][p]['best']} / {f(B['pre'][p]['min'])}"] for p in ("raw", "SNV", "SG1")], "font-size:.92rem")
  + f'<p class="cap" style="text-align:left">{SIM}; SG1 = Savitzky–Golay first derivative (7 points, order 2).</p></div><div><ul class="clean">'
  + '<li>W13 acetic acid: SNV was best, because repacking shifts the whole spectrum in a way unrelated to concentration</li>'
  + '<li>Today: ethanol <strong>displaces</strong> water, so <strong>the overall absorbance level itself carries concentration information</strong>; SNV divides each spectrum by its own SD and erases it</li>'
  + '<li>Same rule as always: <strong>compare by RMSECV, don\'t guess</strong> (W11, W13)</li></ul></div></div>')

# 22 VIP
def vat(M, w):
    return M["vip"]["vip"][M["vip"]["wl"].index(float(w))]
S(F, head("VIP chemistry check (W14)", "Do the high-VIP regions <span class='hi'>match ethanol?</span>") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("vip", "", "48vh") + '</div><div><ul class="clean">'
  + f'<li>✅ <strong>C–H 1st overtone 1680–1760 nm</strong>: &gt;1 on both (NIR-A edge at 1700 nm reaches {vat(A,1700):.2f}) — ethanol itself</li>'
  + f'<li>✅ <strong>Water O–H 1380–1550 nm</strong>: ethanol displaces water, so the falling water band is also a concentration signal (NIR-A up to {vat(A,1450):.2f})</li>'
  + f'<li>🤔 <strong>NIR-A 1190 nm</strong> (C–H 2nd overtone) only {vat(A,1200):.2f}: too weak, the model barely uses it — consistent with the single-wavelength failure</li>'
  + f'<li>🤔 <strong>NIR-B 2060–2090 nm</strong> is low (≈{vat(B,2070):.2f}): ethanol\'s O–H combination band is crowded by <strong>sugar</strong>, so this region alone cannot separate them</li>'
  + f'<li>✅ mean(VIP²): NIR-A {A["vip"]["mean_vip2"]:.2f}, NIR-B {B["vip"]["mean_vip2"]:.2f} — the formula checks out</li></ul>'
  + f'<p class="cap" style="text-align:left">{SIM}. After autoscaling many wavelengths sit slightly above 1, forming a plateau — VIP &gt; 1 means “above average”, not “the only important one”.</p></div></div>', 'data-chart="vip"')

# 23 domain
dA, dB = A["domain"], B["domain"]
def flag(t, lim):
    return f'<b style="color:var(--bad)">{t:.1f}</b>' if t > lim else f"{t:.1f}"
S(F, head("Applicability domain", "Plum wine and raw beer: samples the model <span class='hi'>has never seen</span>") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["Sample", f"NIR-A T² (limit {dA['t2lim']:.1f})", f"NIR-B T² (limit {dB['t2lim']:.1f})", "NIR-B prediction"],
          [[names[s], flag(dA[s]["t2"], dA["t2lim"]), flag(dB[s]["t2"], dB["t2lim"]), f"{B['per_sample'][s]['mean']:.2f} ({B['per_sample'][s]['ref']:g})"]
           for s in ("TST-13", "SAKE", "RICE", "BEER-dist", "BEER-raw", "UME")], "font-size:.86rem")
  + f'<p class="cap" style="text-align:left">{SIM}; T² from a PCA with as many components as PLS LVs; limit = 95th percentile of leave-one-sample-out T² on the calibration set. Red = above limit.</p></div><div><ul class="clean">'
  + '<li><strong>Plum wine</strong>: ≈15 % sugar, far beyond the 0–6 % in calibration → T² exceeds the limit on both instruments. The prediction happens to be close to the label, but that <strong>does not make it trustworthy</strong></li>'
  + '<li><strong>Raw beer</strong>: haze and residual bubbles shift the baseline → high T²; back inside the domain after distillation</li>'
  + '<li>Handle it as in W14: <strong>flag, check, never silently delete</strong>; to measure plum wine, add high-sugar standards to the calibration</li></ul></div></div>')

# 24 err chart
S(F, head("Three-method comparison ①", "Same test samples, <span class='hi'>errors side by side</span>") + chart("errbar", f"{SIM}: mean error of 3 scans (predicted − label / prepared value). ★ Plum wine is not in the test set; domain check only.", "50vh"), 'data-chart="errbar"')

# 25 comparison table
S(F, head("Three-method comparison ②", "No best instrument — only the <span class='hi'>best fit for the situation</span>") + table(
    ["", "Raman 785 nm + internal std", "NIR-A 900–1700 nm + PLS", "NIR-B 1350–2150 nm + PLS"],
    [["RMSEP (% v/v)", f"{f(RR['rmsep'])}", f"{f(A['rmsep'])} ({A['lv']} LV)", f"{f(B['rmsep'])} ({B['lv']} LV)"],
     ["Calibration", "Single-peak area ratio (a straight line)", "Multivariate PLS", "Multivariate PLS"],
     ["Sample prep", "Add internal std, make up to volume; dark samples need baseline correction or distillation", "Degas only, reagent-free", "Degas only, reagent-free"],
     ["Time per scan", "≈10–20 s (integration)", "Seconds", "Seconds"],
     ["Main interferences", "Fluorescence, laser intensity drift", "Temperature, path length, sugar; weak signal", "Temperature, path length, sugar; 1940 nm saturation"],
     ["Through a glass bottle", "Yes (glass is a weak Raman scatterer)", "Possible (transflectance setup)", "Possible (transflectance setup)"],
     ["Standards needed", "5–6 are enough for a line", "Must span every source of variation (a dozen or more)", "Same"]], "margin-top:8px;font-size:.82rem")
  + f'<p class="cap" style="text-align:left">{SIM}. Extension: Raman can also use PLS (simulated RMSECV ≈ {min(R["pls_rmsecv"]):.2f}) — selective spectra plus multivariate modelling is often best.</p>')

# 26-29 games
S(F, '''<div class="game no-nav"><div class="game-head"><span class="tag a">Mini-game ②</span><span class="gt">NIR or Raman?</span><span class="score" id="g1score">0 / 8</span></div>
<div class="game-q">Click a card, then click the column it belongs to.</div><div class="pool" id="g1pool"></div><div class="buckets" id="g1buckets"></div><div class="fb" id="g1fb"></div>
<div class="btnrow"><button class="btn" id="g1check">Check answers</button><button class="btn ghost" id="g1reset">Reset</button></div></div>''', 'data-game="g1"')
S(F, '''<div class="game no-nav"><div class="game-head"><span class="tag a">Mini-game ③</span><span class="gt">Order the Raman internal-standard workflow</span><span class="score" id="g4score">— / 8</span></div>
<div class="game-q">Use ▲▼ to put the 8 steps in the right order.</div><div class="sortlist" id="g4list"></div><div class="fb" id="g4fb"></div>
<div class="btnrow"><button class="btn" id="g4check">Check order</button><button class="btn ghost" id="g4reset">Shuffle</button></div></div>''', 'data-game="g4"')
S(F, '''<div class="game no-nav"><div class="game-head"><span class="tag a">Mini-game ④</span><span class="gt">Principles quiz</span><span class="score" id="g2score">0 / 6</span></div>
<div class="game-q" id="g2q"></div><div class="opts" id="g2opts"></div><div class="fb" id="g2fb"></div>
<div class="btnrow"><button class="btn ghost" id="g2next" style="display:none">Next →</button></div></div>''', 'data-game="g2"')
S(F, '''<div class="game no-nav"><div class="game-head"><span class="tag a">Mini-game ⑤</span><span class="gt">Decision challenge: which method?</span><span class="score" id="g5score">0 / 5</span></div>
<div class="game-q" id="g5q"></div><div class="opts" id="g5opts"></div><div class="fb" id="g5fb"></div>
<div class="btnrow"><button class="btn ghost" id="g5next" style="display:none">Next →</button></div></div>''', 'data-game="g5"')

# 30 Orange
S(ACT, head("Orange workflow: ORX", "Two flows: one line for Raman, one PLS for NIR") + '<div class="grid2" style="margin-top:10px">'
  + card("g", "🟣", "Raman (wx_ethanol_raman.csv)", "File → Preprocess Spectra (<strong>SG smoothing, 7 points</strong>) → <strong>Integrate Spectra</strong> (Integral from baseline: 862–902, 968–994 cm⁻¹) → <strong>Feature Constructor</strong>: ratio = A880 / A981 → Select Rows (split = calibration) → <strong>Linear Regression</strong> (ratio → ethanol) → Test and Score (Test on test data)")
  + card("b", "🔵", "NIR (wx_ethanol_nirA.csv / nirB.csv)", "File → Preprocess Spectra (NIR-B: <strong>Cut</strong> to exclude 1870–2010 nm) → Select Rows (split = calibration) → <strong>PLS</strong> (Components = "
         + f"{A['lv']} / {B['lv']}, Scale ✓) → Test and Score ① (CV by feature: sample_id → RMSECV) + ② (Test on test data → RMSEP)")
  + '</div><div class="note" style="margin-top:14px"><strong>Workflow file:</strong> <code>orange/ORX_ethanol_nir_raman.ows</code> (keep it in the same folder as the three CSVs, or download the whole zip; widget titles are in Chinese). Try: ① set NIR-B PLS to 1–10 components and find the RMSECV minimum; ② add SNV and confirm it is worse this time; ③ read the plum-wine value in Predictions and interpret it together with the T² result.</div>')

# 31 homework
S(ACT, head("Homework", "Model report card × 3 + method choice") + '<div class="grid2" style="margin-top:14px">'
  + card("b", "📥", "Assemble the class data", "Long-format data for all three instruments: sample_id, rep, split, ethanol, sugar; the 3 scans share one sample_id and the measurement order is recorded")
  + card("a", "📈", "Raman calibration", "Spectra (label 880 and 981 cm⁻¹), calibration line, R², LOD; compare RMSEP for peak height / area / area ratio")
  + card("g", "📊", "PLS on both NIR instruments", "RMSECV vs LV plots, preprocessing comparison, RMSEC / RMSECV / RMSEP / bias / R², VIP plot with chemical interpretation")
  + card("b", "🆚", "Choose a method", "Complete the three-method table; pick one scenario — on-line distillery monitoring, customs screening of sealed bottles, or developing a new plum wine — and justify your instrument")
  + '</div><p class="subtitle" style="margin-top:12px">Colab NBX: ' + link("https://colab.research.google.com/github/Tai-ShengYeh/food-analysis-lab/blob/main/notebooks/NBX_ethanol_nir_raman.en.ipynb", "Open NBX in Colab ↗")
  + '<span style="white-space:nowrap">　· No-code option: ' + link("../../tools.en.html#ORX", "Orange workflow ORX ↗") + '</span>.</p>')

# 32 discussion
S(ACT, head("Report discussion", "Eight questions for your report") + '<div class="grid2" style="margin-top:10px"><ul class="clean">'
  + '<li>Using selection rules, explain why water dominates NIR but plays a minor role in Raman. How does this affect sample preparation?</li>'
  + '<li>What makes a good internal standard? Compare sulfate and methanol. What else could you use?</li>'
  + '<li>When is an internal standard better than standard addition? Which suits today\'s beverages?</li>'
  + '<li>Why make the distillate back up to the original volume? If you did not, how would you correct?</li></ul><ul class="clean">'
  + '<li>Why does single-wavelength NIR fail? Give at least three physical reasons</li>'
  + '<li>How many LVs did your PLS use? Try to match each LV to a source of variation</li>'
  + '<li>The label value is not the true value: how does its uncertainty set a floor on RMSEP (W13)?</li>'
  + '<li>List three sources of error and say whether each biases results high or low</li></ul></div>'
  + f'<p class="cap" style="text-align:left">Some questions are adapted from the report questions in the JCE supporting information ({JCE}).</p>')

# 33 self-check
S(ACT, head("Self-check", "By the end of today you should be able to…") + '<ul class="checklist no-nav" id="selfcheck" style="margin-top:18px;max-width:1000px">'
  + "".join(f'<li data-k><span class="bx">✓</span>{t}</li>' for t in [
      "Explain with dipole moment vs polarizability why NIR and Raman are complementary, and the role of water in each",
      "Name ethanol's bands on NIR-A, NIR-B and Raman, and why NIR-B excludes 1870–2010 nm",
      "Explain how the 785 nm laser, baseline subtraction and distillation each deal with fluorescence",
      "Build a calibration line from internal-standard area ratios, report R² and LOD, and apply dilution factors correctly",
      "Explain why single-wavelength NIR fails and how PLS separates temperature, path length and sugar",
      "Choose LVs by grouped cross-validation, compare preprocessing by RMSECV, and check VIP against chemistry",
      "Use T² to decide whether plum wine or raw beer is outside the applicability domain, and know what to do about it",
      "Choose a suitable method for a situation from accuracy, speed, sample preparation and interferences"])
  + '</ul><p class="cap" style="text-align:left">Click to tick — make sure you really can.</p>')

# ------------------------------------------------------------------ JS (same chart patch as the zh page)
new_init = r'''function initChart(id){
  if(chartDone[id]||typeof Chart==='undefined'||!CFG.charts||!CFG.charts[id]) return; chartDone[id]=1;
  Chart.defaults.font.family="'Segoe UI',system-ui,'Noto Sans TC',sans-serif"; Chart.defaults.color='#48597a';
  var c=CFG.charts[id], xy=!!c.xy;
  var el=document.getElementById('chart_'+id); if(!el) return;
  var ds=c.datasets.map(function(d){return {label:d.label,data:d.data,
    backgroundColor:d.color||'#1f6feb',borderColor:d.color||'#1f6feb',borderRadius:5,
    borderWidth:(xy?2:1),pointRadius:(d.pr!=null?d.pr:(xy?0:3)),showLine:(xy?d.line!==false:undefined),
    borderDash:d.dash||[],fill:false,tension:(xy?0:.3),spanGaps:false}});
  var opt={responsive:true,maintainAspectRatio:false,animation:{duration:400},
    plugins:{legend:{display:(c.datasets.length>1),position:'top',labels:{boxWidth:14}}},
    scales:{y:{beginAtZero:(c.zero!==false),title:{display:!!c.yTitle,text:c.yTitle||''}}}};
  if(xy){opt.scales.x={type:'linear',min:c.xmin,max:c.xmax,title:{display:!!c.xTitle,text:c.xTitle||''}};}
  new Chart(el,{type:(xy?'scatter':(c.type||'bar')),data:(xy?{datasets:ds}:{labels:c.labels,datasets:ds}),options:opt});
}'''
i0 = JS.index("function initChart(id){")
i1 = JS.index("/* ---------- games")
JS2 = JS[:i0] + new_init + "\n\n" + JS[i1:]
old_show = "var ch=slides[cur].dataset.chart; if(ch) initChart(ch);"
assert old_show in JS2
JS2 = JS2.replace(old_show, "var ch=slides[cur].dataset.chart; if(ch) ch.split(',').forEach(initChart);")

body = "".join(s.replace('<section class="slide"', f'<section class="slide" data-slide="{k}"', 1) for k, s in enumerate(slides, 1))
html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WX Ethanol: NIR × Raman · Food Analysis Lab</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;900&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script><style>{CSS}</style><style>{LANGCSS}</style></head><body>
<a id="langToggle" href="index.html" hreflang="zh-Hant" aria-label="切換到中文">中文</a>
<div id="progress"></div><div id="section-tag"></div><div id="brand">Food Analysis Lab · WX Ethanol</div><div id="pageInfo"></div>
<div id="hint">← → / Space to change slide · F fullscreen · Tap either side to turn pages</div>
{body}
<script>window.CFG={json.dumps(CFG, ensure_ascii=False)};
{JS2}</script>
<script>document.addEventListener('click',function(e){{var li=e.target.closest('#selfcheck li');if(li)li.classList.toggle('done')}});</script>
</body></html>'''
open(os.path.join(ROOT, "index.en.html"), "w", encoding="utf-8").write(html)
print("slides:", len(slides), "bytes:", len(html.encode()))
