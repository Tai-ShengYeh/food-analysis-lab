# WX Ethanol in Beverages: Two NIR Spectrometers × 785 nm Raman — Instructor / TA Guide

Adapted from Boglaev, S. et al. "Quantitative Analysis of Ethanol in Beer Using ATR-IR and Raman", *J. Chem. Educ.* 2026, doi:10.1021/acs.jchemed.6c00623.
Our lab has no ATR-IR, so the experiment compares three stations instead: **NIR-A 900–1700 nm, NIR-B 1350–2150 nm and Raman 785 nm**. It builds on W13 (PLS) and W14 (VIP / T²).

(Chinese version: `教師手冊.md`)

---

## 1. Files and where they go

| This folder | Location in the course repo | Notes |
|---|---|---|
| `index.html` | `labs/wx_ethanol_nir_raman/index.html` | 33-slide deck in Chinese (W13's layout, navigation and mini-game code) |
| `index.en.html` | `labs/wx_ethanol_nir_raman/index.en.html` | English deck: same 33 slides, same numbers; EN / 中文 toggle at the top |
| `data/wx_ethanol_nirA.csv`, `nirB.csv`, `raman.csv` | `orange/` | Orange format (`mD#` / `mC#` / `cC#` headers), the same convention as `or13_acetic.csv` |
| `notebooks/NBX_ethanol_nir_raman.ipynb`, `NBX_ethanol_nir_raman.en.ipynb` | `notebooks/` | Colab notebooks (Chinese / English). They read a local copy first, then fall back to the raw GitHub files in `orange/` |
| `sim/simulate.py` → `build_page.py` + `build_page_en.py` → `make_notebook.py` + `make_notebook_en.py` | (no need to upload) | numpy only. Rerun in this order after changing the simulation; slide numbers in both languages update automatically. **Chinese and English are separate scripts: if you change a slide or cell, change both** |

Every number on the slides is read from `data/results.json` and labelled "teaching simulation (not measured data)". After the first run of the class, put the measured class data into the CSVs and rerun `build_page.py` and `build_page_en.py`.

Not yet made: the Orange `.ows` workflow, the tour video and the interactive lab. Slide 30 lists the ORX widget steps; build them in Orange and save as `.ows`.

---

## 2. Reagents and equipment (one set for a class of about 5 groups)

**Reagents**
- Absolute ethanol (≥99.5 %), about 100 mL
- Sucrose (reagent grade), about 30 g → TA prepares **30 % w/v sucrose stock**, 100 mL
- Anhydrous sodium sulfate, Na₂SO₄ → TA prepares **0.50 M stock**: 7.10 g made up to 100 mL (the class needs about 60 mL)
- Deionised water
- Beverages: 2 bottles of pale beer (one for the TA to distil), sake, rice wine, kaoliang, plum wine (one bottle each; avoid dark or hazy products)

**Equipment**
- 25 mL volumetric flasks × 16 (standards, shared by the class; each group prepares 3–4)
- 10 mL volumetric flasks × 22 (for adding the Raman internal standard; or pipette 2.00 mL + 8.00 mL accurately into vials)
- Volumetric pipettes or adjustable micropipettes (1–5 mL)
- 1 mm quartz cuvettes × 2 (one per NIR instrument); 10 mm quartz cuvette or glass vial (Raman)
- Ultrasonic bath (degassing beer)
- Distillation apparatus (TA demonstration) and a 100 mL volumetric flask
- 785 nm laser safety goggles (chosen for the Raman instrument's laser power and wavelength)

---

## 3. Preparation timeline

| When | Task |
|---|---|
| One week before | **Na₂SO₄ internal-standard pilot** (section 4). Confirm both NIR instruments can measure a 1 mm cuvette in **transmission**, and decide on the reference (empty cuvette or air) |
| One week before | Fix the Raman settings (laser power, integration time, number of averages) so the 880 cm⁻¹ peak of 20 % ethanol stays within the detector's linear range and does not saturate |
| Day before | Prepare 0.50 M Na₂SO₄ and 30 % w/v sucrose stocks; refrigerate the beverages |
| Before class | Distil one beer: distil 100.0 mL, collect about 70 mL, **make it back up to volume in a 100 mL volumetric flask**. Bring all samples to room temperature (20–25 °C) |
| Weekly | Opened, degassed beer grows yeast or mould within about a week (the JCE authors' experience): **prepare fresh each week** |

---

## 4. Pilot run required: the Na₂SO₄ internal standard

The JCE paper used methanol as the internal standard. This lab switches to sulfate (ν₁ ≈ 981 cm⁻¹) because it is low in toxicity and its peak falls in the gap between ethanol's 880 and 1052 cm⁻¹ bands. **This change has not yet been validated on your instruments.** Before the first class, run STD-00, STD-10 and STD-20 and confirm:

1. The 981 cm⁻¹ peak is strong enough at 0.10 M final concentration (raise to 0.20 M if it is too weak).
2. Nothing precipitates or turns cloudy in 20 % ethanol. Sodium sulfate is less soluble in ethanol–water mixtures.
3. The 981 peak area is similar across the three (variation < 5 %), and its position and width do not change with ethanol concentration.
4. The integration windows on the slides (862–902 and 968–994 cm⁻¹) suit your spectra; adjust them to the real peak widths if your instrument's resolution differs.

If the pilot fails, go back to JCE's methanol internal standard: work in the fume hood throughout, and note that methanol's C–O peak (about 1030–1050 cm⁻¹) sits next to ethanol's 1052 cm⁻¹ band. Another option is to skip the internal standard and use Raman PLS (simulated RMSECV ≈ 0.19 % v/v).

---

## 5. Station rotation (Latin square)

| Round | NIR-A | NIR-B | Raman |
|---|---|---|---|
| 1 | Team 1 · Block ① | Team 2 · Block ② | Team 3 · Block ③ |
| 2 | Team 3 · Block ② | Team 1 · Block ③ | Team 2 · Block ① |
| 3 | Team 2 · Block ③ | Team 3 · Block ① | Team 1 · Block ② |

- Block ①: STD-00, 02, 04, 06, 08, 00S, TST-05
- Block ②: STD-10, 12, 14, 16, 18, 20, 20S, TST-13
- Block ③: TST-17, beer (not distilled), beer (distilled), sake, rice wine, kaoliang ÷5, plum wine

Measure each solution 3 times (NIR: repack the cuvette; Raman: re-seat the cuvette) and save each scan separately, with `sample_id` and `rep` in the file name.
**Randomise** the measurement order within each block. Re-measure STD-10 every 30 minutes as a check sample.
Pool the class data in a shared spreadsheet with the same columns as the CSVs: `sample_id, instrument, rep, split, sugar_pct, kind, ethanol_pct, spectrum…`.

---

## 6. Expected results (teaching simulation; real data may differ)

| Method | LV | RMSECV | RMSEP (% v/v) | Notes |
|---|---|---|---|---|
| Raman internal-standard area ratio | — | — | 0.33 | LOD ≈ 1.3 %; without internal standard 1.18; raw peak height 12.1 (ruined by fluorescence) |
| NIR-A PLS (raw) | 5 | 0.46 | 0.47 | A single wavelength at 1190 nm gives RMSEP ≈ 6 — unusable |
| NIR-B PLS (raw, 1870–2010 nm excluded) | 6 | 0.14 | 0.19 | A single wavelength at 1690 nm gives ≈ 0.46, but overestimates plum wine by ≈ 1.7 % |
| Raman PLS (SNV, 400–1500 cm⁻¹) | 3 | 0.19 | — | Extension exercise |

Points students should take away:
- This time SNV is worse than raw (the opposite of W13): ethanol displaces water, so the overall level of the spectrum itself carries concentration information.
- NIR-B VIP is actually low at 2060–2090 nm, because ethanol's O–H combination band overlaps with sugar.
- Plum wine (≈ 15 % sugar) exceeds the T² limit on both NIR instruments. Even though its prediction is close to the label, it must be flagged as "outside the applicability domain".

---

## 7. Safety

- 785 nm lasers are usually Class 3B (check the instrument label) and **invisible**. Always wear goggles rated for the wavelength; switch the laser off or close the shutter before moving the probe.
- Absolute ethanol and kaoliang are flammable; keep them away from hot plates. The TA runs the distillation in a fume hood.
- No beverage sample may be drunk or taken out of the lab.
- Collect waste with ≥ 20 % ethanol as non-halogenated organic waste; dispose of dilute solutions according to university rules.

---

## 8. Assessment suggestions

- **Model report card × 3**: preprocessing, LVs, RMSEC / RMSECV / RMSEP, bias, R², applicability domain; for Raman also R² of the calibration line and LOD.
- **Three-method comparison table + scenario decision** (choose one: on-line distillery monitoring / customs screening of sealed bottles / developing a new plum wine).
- The 8 report discussion questions on slide 32, some adapted from the JCE supporting information.
- In the JCE assessment, students were weakest at "differentiating IR and Raman from physical principles" (52 % achieved). Consider weighting this in the report or a quiz.

---

## 9. Known limitations

- Spectra, RMSE values and VIP all come from the physical toy model in `sim/simulate.py` (Gaussian / Lorentzian bands, temperature shifts, path-length variation, fluorescence and shot noise). **They are not measured data.** Band positions are typical literature values; trust your measured spectra.
- The "reference values" for beverages are label values, which have their own tolerance and are not true values. For a more rigorous reference, distil and measure density.
- The calibration set only covers 0–6 % sugar. To measure sweet wines, add high-sugar standards to the calibration set.
