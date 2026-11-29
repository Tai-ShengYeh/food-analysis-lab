"""Write ../notebooks/NBX_ethanol_nir_raman.en.ipynb — English mirror of make_notebook.py.
Same code and numbers; comments, table columns and plot labels in English.
If you change a cell in make_notebook.py, change it here too."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "notebooks")
os.makedirs(OUT, exist_ok=True)
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md("""
# NBX　Ethanol in beverages: two NIR spectrometers × 785 nm Raman

Food Analysis Lab · WX elective　|　Slides: `labs/wx_ethanol_nir_raman/index.en.html`

This notebook does four things:
1. **Raman internal standard**: baseline-corrected integration of 880 cm⁻¹ (ethanol) and 981 cm⁻¹ (sulfate internal standard), a calibration line and LOD, and a comparison of peak height / area / area ratio.
2. **NIR at a single wavelength**: try quantifying from one wavelength and see why it fails.
3. **NIR PLS** (W13): choose LVs by cross-validation grouped by `sample_id`, compare preprocessing, report RMSEC / RMSECV / RMSEP / bias / R² / RPD.
4. **VIP and applicability domain** (W14): check VIP against chemistry, use T² to decide whether plum wine and undistilled beer are out of range, and compare the three methods.

> ⚠️ The bundled CSV files are a **teaching simulation (not measured data)**. For the assignment, replace the three files with your class's measurements (same columns).
""")
code("""
import numpy as np, pandas as pd, matplotlib.pyplot as plt, os
from sklearn.cross_decomposition import PLSRegression
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
plt.rcParams['axes.unicode_minus'] = False

BASE = 'https://raw.githubusercontent.com/Tai-ShengYeh/food-analysis-lab/main/orange/'
def load(name):
    # use a local copy (this folder, ../orange or ../data) if there is one; otherwise download from GitHub
    for p in (name, os.path.join('..', 'orange', name), os.path.join('..', 'data', name)):
        if os.path.exists(p):
            return pd.read_csv(p)
    return pd.read_csv(BASE + name)

def split_xy(df):
    meta = [c for c in df.columns if '#' in c]
    X = df.drop(columns=meta)
    axis = X.columns.astype(float).values
    info = df[meta].copy()
    info.columns = [c.split('#', 1)[1] for c in meta]
    return info, axis, X.values.astype(float)

raman = load('wx_ethanol_raman.csv'); nirA = load('wx_ethanol_nirA.csv'); nirB = load('wx_ethanol_nirB.csv')
infoR, rs, XR = split_xy(raman)
infoA, wlA, XA = split_xy(nirA)
infoB, wlB, XB = split_xy(nirB)
info = infoA            # the three files list rows in the same order
y = info['ethanol_pct'].values
groups = info['sample_id'].values
cal = (info['split'] == 'calibration').values
tst = (info['split'] == 'test').values
print(XR.shape, XA.shape, XB.shape)
info.drop_duplicates('sample_id')[['sample_id', 'split', 'ethanol_pct', 'sugar_pct', 'kind']]
""")

md("""
## 1　Look at the spectra

Raw NIR spectra are almost entirely water (1450 nm, 1940 nm), so plot the difference “sample − 0 % water” to see ethanol. Raman shows the 880 cm⁻¹ peak directly.
""")
code("""
def mean_of(X, sid):
    return X[groups == sid].mean(0)
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
for sid, c in (('STD-10', 'tab:orange'), ('STD-20', 'tab:red'), ('UME', 'tab:green')):
    ax[0].plot(wlA, mean_of(XA, sid) - mean_of(XA, 'STD-00'), c=c, label=sid + ' − STD-00')
    dB = mean_of(XB, sid) - mean_of(XB, 'STD-00')
    dB[(wlB >= 1870) & (wlB <= 2010)] = np.nan          # saturated region: not plotted
    ax[1].plot(wlB, dB, c=c, label=sid + ' − STD-00')
for sid, c in (('STD-00', 'tab:blue'), ('STD-10', 'tab:orange'), ('STD-20', 'tab:red'), ('BEER-raw', 'tab:brown')):
    ax[2].plot(rs, mean_of(XR, sid), c=c, label=sid)
ax[0].set(title='NIR-A difference spectra', xlabel='nm', ylabel='ΔA'); ax[1].set(title='NIR-B difference spectra', xlabel='nm')
ax[2].set(title='Raman 785 nm', xlabel='Raman shift (cm$^{-1}$)', ylabel='counts')
for a in ax: a.legend(fontsize=8)
plt.tight_layout(); plt.show()
""")

md("""
## 2　Raman internal standard

**Identical treatment is the key**: every standard and sample gets 8.00 mL + 2.00 mL 0.50 M Na₂SO₄, made up to 10 mL, so the 1.25× dilution cancels and the calibration uses the original concentration directly.

Integration: average a short window on each side of the peak as baseline end points, subtract the straight line between them, then sum (points are 4 cm⁻¹ apart).
""")
code("""
step = rs[1] - rs[0]
def band_area(X, lo, hi, bl_lo, bl_hi):
    m1 = (rs >= bl_lo[0]) & (rs <= bl_lo[1]); m2 = (rs >= bl_hi[0]) & (rs <= bl_hi[1])
    y1, x1 = X[:, m1].mean(1), rs[m1].mean(); y2, x2 = X[:, m2].mean(1), rs[m2].mean()
    sel = (rs >= lo) & (rs <= hi)
    base = y1[:, None] + (y2 - y1)[:, None] * (rs[sel] - x1) / (x2 - x1)
    return (X[:, sel] - base).sum(1) * step

A880 = band_area(XR, 862, 902, (850, 857), (905, 912))     # ethanol C–C–O
A981 = band_area(XR, 968, 994, (950, 958), (1000, 1006))   # sulfate ν1 (internal standard)
H880 = XR[:, np.argmin(abs(rs - 880))]                     # raw peak height (no baseline, no IS)

def rmse(e): return float(np.sqrt(np.mean(np.square(e))))
rows = []
for name, x in (('raw 880 peak height', H880), ('baseline-corrected area (no IS)', A880), ('area ÷ internal-standard area', A880 / A981)):
    slope, icpt = np.polyfit(y[cal], x[cal], 1)
    pred = (x - icpt) / slope
    fit = slope * y[cal] + icpt
    r2 = 1 - np.sum((x[cal] - fit) ** 2) / np.sum((x[cal] - x[cal].mean()) ** 2)
    syx = np.sqrt(np.sum((x[cal] - fit) ** 2) / (cal.sum() - 2))
    rows.append(dict(method=name, slope=slope, intercept=icpt, R2=r2, LOD=3.3 * syx / slope,
                     RMSEP=rmse(pred[tst] - y[tst]), bias=float(np.mean(pred[tst] - y[tst])),
                     raw_beer=pred[groups == 'BEER-raw'].mean(), plum_wine=pred[groups == 'UME'].mean()))
    if name.startswith('area ÷'):
        ratio, ratio_pred, ratio_coef = x, pred, (slope, icpt)
pd.DataFrame(rows).round(4)
""")
code("""
plt.figure(figsize=(5.5, 4))
plt.scatter(y[cal], ratio[cal], label='calibration standards')
xx = np.array([0, 20]); plt.plot(xx, ratio_coef[0] * xx + ratio_coef[1], c='tab:orange',
         label=f'y = {ratio_coef[0]:.4f}x {ratio_coef[1]:+.4f}')
plt.xlabel('ethanol (% v/v)'); plt.ylabel('A880 / A981'); plt.legend(); plt.show()

# kaoliang: diluted 1:5 first (5.00 mL -> 25.00 mL), so multiply by 5
k = groups == 'KAOL-5x'
print('kaoliang diluted %.2f %%  -> original %.1f %% v/v (label 58 %%)' % (ratio_pred[k].mean(), 5 * ratio_pred[k].mean()))
""")

md("""
## 3　NIR at a single wavelength (the W07 standard-curve approach)

Take one ethanol wavelength minus a nearby reference wavelength as the “absorbance” and fit a standard curve. How large is the test-set error, and what do sake and plum wine come out as?
""")
code("""
def univariate(X, wl, w_peak, w_ref):
    j, k = np.argmin(abs(wl - w_peak)), np.argmin(abs(wl - w_ref))
    a = X[:, j] - X[:, k]
    m, b = np.polyfit(y[cal], a[cal], 1)
    pred = (a - b) / m
    return dict(wavelengths=f'{wl[j]:.0f} − {wl[k]:.0f} nm', RMSEP=rmse(pred[tst] - y[tst]),
                sake=pred[groups == 'SAKE'].mean(), plum_wine=pred[groups == 'UME'].mean())
pd.DataFrame([dict(instrument='NIR-A', **univariate(XA, wlA, 1192, 1110)),
              dict(instrument='NIR-B', **univariate(XB, wlB, 1695, 1640))]).round(2)
""")

md("""
## 4　NIR PLS (W13)

* `PLSRegression(scale=True)`: the same as **Scale ✓** in Orange's PLS widget (autoscaling).
* Cross-validation uses `LeaveOneGroupOut` grouped by `sample_id`: the 3 scans of one solution leave together, so there is no data leakage.
* NIR-B first excludes 1870–2010 nm (the saturated 1940 nm water band).
* LV rule: **the fewest LVs whose RMSECV is within 5 % of the minimum**.
""")
code("""
def snv(X): return (X - X.mean(1, keepdims=True)) / X.std(1, ddof=1, keepdims=True)
def sg1(X, win=7, poly=2):
    half = win // 2; x = np.arange(-half, half + 1)
    coef = np.linalg.pinv(np.vander(x, poly + 1, increasing=True))[1]
    Xp = np.pad(X, ((0, 0), (half, half)), mode='edge')
    return np.array([np.convolve(r, coef[::-1], mode='valid') for r in Xp])

keepB = ~((wlB >= 1870) & (wlB <= 2010))
SETS = {'NIR-A': (XA, wlA), 'NIR-B': (XB[:, keepB], wlB[keepB])}
logo = LeaveOneGroupOut()

def rmsecv_curve(Xp, max_lv=10):
    out = []
    for a in range(1, max_lv + 1):
        yp = cross_val_predict(PLSRegression(n_components=a), Xp[cal], y[cal],
                               groups=groups[cal], cv=logo).ravel()
        out.append(rmse(yp - y[cal]))
    return np.array(out)

def pick_lv(curve):
    return int(np.argmax(curve <= 1.05 * curve.min())) + 1

pre_tab, curves = [], {}
for ins, (X, wl) in SETS.items():
    for pname, Xp in (('raw', X), ('SNV', snv(X)), ('SG1', sg1(X))):
        cv = rmsecv_curve(Xp); curves[(ins, pname)] = cv
        pre_tab.append(dict(instrument=ins, preprocessing=pname, LV=pick_lv(cv), min_RMSECV=cv.min()))
pd.DataFrame(pre_tab).round(3)
""")
code("""
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
for a, ins in zip(ax, SETS):
    X, wl = SETS[ins]
    rmsec = [rmse(PLSRegression(n_components=k).fit(X[cal], y[cal]).predict(X[cal]).ravel() - y[cal]) for k in range(1, 11)]
    a.plot(range(1, 11), rmsec, 'o-', label='RMSEC'); a.plot(range(1, 11), curves[(ins, 'raw')], 'o-', label='RMSECV')
    a.set(title=ins + ' (raw)', xlabel='LV', ylabel='% v/v'); a.legend()
plt.tight_layout(); plt.show()
""")
code("""
def report_card(ins, pname='raw'):
    X, wl = SETS[ins]
    Xp = {'raw': X, 'SNV': snv(X), 'SG1': sg1(X)}[pname]
    a = pick_lv(curves[(ins, pname)])
    pls = PLSRegression(n_components=a).fit(Xp[cal], y[cal])
    ycv = cross_val_predict(PLSRegression(n_components=a), Xp[cal], y[cal], groups=groups[cal], cv=logo).ravel()
    yp = pls.predict(Xp).ravel()
    e = yp[tst] - y[tst]
    sd = np.std(y[tst], ddof=1)
    card = dict(instrument=ins, preprocessing=pname, LV=a,
                RMSEC=rmse(pls.predict(Xp[cal]).ravel() - y[cal]), RMSECV=rmse(ycv - y[cal]),
                RMSEP=rmse(e), bias=e.mean(), R2=1 - np.sum(e ** 2) / np.sum((y[tst] - y[tst].mean()) ** 2),
                RPD=sd / rmse(e))
    return card, pls, Xp, yp
cards, models = [], {}
for ins in SETS:
    c, pls, Xp, yp = report_card(ins); cards.append(c); models[ins] = (pls, Xp, yp)
pd.DataFrame(cards).round(3)
""")
md("""
**Why is RPD so high?** RPD = SD(test set) ÷ RMSEP. Today's test set runs from 4.5 % to 19.5 %, so its SD is large and RPD is inflated — as W13 said, read RPD together with RMSEP, bias and the acceptable error.
""")

md("""
## 5　VIP chemistry check (W14)

Three checks: VIP values must not all be equal, mean(VIP²) must equal 1, and high-VIP regions must match the chemistry (ethanol C–H, water O–H).
""")
code("""
def vip(pls):
    W, T, Q = pls.x_weights_, pls.x_scores_, pls.y_loadings_
    ssy = (Q[0] ** 2) * (T ** 2).sum(0)
    Wn = (W / np.linalg.norm(W, axis=0)) ** 2
    return np.sqrt(W.shape[0] * (Wn * ssy).sum(1) / ssy.sum())
plt.figure(figsize=(10, 3.6))
for ins, c in (('NIR-A', 'tab:blue'), ('NIR-B', 'tab:orange')):
    v = vip(models[ins][0]); wl = SETS[ins][1]
    vv = v.copy().astype(float)
    if ins == 'NIR-B':                       # break the line at the excluded region
        gap = np.where(np.diff(wl) > 15)[0][0] + 1
        wl = np.insert(wl, gap, np.nan); vv = np.insert(vv, gap, np.nan)
    plt.plot(wl, vv, '.-', c=c, label=f'{ins}　mean(VIP²)={np.mean(v**2):.3f}')
    print(ins, 'top-8 VIP wavelengths:', SETS[ins][1][np.argsort(-v)[:8]])
plt.axhline(1, c='r', ls='--'); plt.xlabel('nm'); plt.ylabel('VIP'); plt.legend(); plt.show()
""")

md("""
## 6　Applicability domain: T² (W14)

Build a PCA model of the calibration set with as many components as the PLS model has LVs. The limit is the 95th percentile of leave-one-sample-out T² on the calibration set (more conservative than the formula limit, and easier to explain).
""")
code("""
def pca_t2(Xc, Xn, k):
    mu = Xc.mean(0); U, s, Vt = np.linalg.svd(Xc - mu, full_matrices=False)
    lam = s ** 2 / (len(Xc) - 1); P = Vt[:k].T
    return (((Xn - mu) @ P) ** 2 / lam[:k]).sum(1)
rows = []
for ins in SETS:
    pls, Xp, yp = models[ins]; k = pls.n_components
    t2 = pca_t2(Xp[cal], Xp, k)
    cv_t2 = np.concatenate([pca_t2(Xp[cal][groups[cal] != g], Xp[cal][groups[cal] == g], k) for g in np.unique(groups[cal])])
    lim = np.percentile(cv_t2, 95)
    for sid in ['TST-13', 'SAKE', 'RICE', 'BEER-dist', 'BEER-raw', 'UME']:
        m = groups == sid
        rows.append(dict(instrument=ins, sample=sid, T2=t2[m].mean(), limit=lim, above_limit=t2[m].mean() > lim,
                         predicted=yp[m].mean(), label=y[m][0]))
pd.DataFrame(rows).round(2)
""")

md("""
## 7　Three-method comparison
""")
code("""
cmp_rows = [dict(method='Raman internal-standard area ratio', RMSEP=rmse(ratio_pred[tst] - y[tst]), bias=np.mean(ratio_pred[tst] - y[tst]))]
for c in cards:
    cmp_rows.append(dict(method=f"{c['instrument']} PLS ({c['LV']} LV)", RMSEP=c['RMSEP'], bias=c['bias']))
display(pd.DataFrame(cmp_rows).round(3))

ids = ['TST-05', 'TST-13', 'TST-17', 'BEER-raw', 'BEER-dist', 'SAKE', 'RICE', 'KAOL-5x', 'UME']
err = pd.DataFrame({'Raman': [ratio_pred[groups == s].mean() - y[groups == s][0] for s in ids],
                    'NIR-A': [models['NIR-A'][2][groups == s].mean() - y[groups == s][0] for s in ids],
                    'NIR-B': [models['NIR-B'][2][groups == s].mean() - y[groups == s][0] for s in ids]}, index=ids)
err.plot.bar(figsize=(10, 3.6)); plt.axhline(0, c='k', lw=.8); plt.ylabel('predicted − reference (% v/v)'); plt.show()
""")

md("""
## 8　Assignment and extensions

1. Swap in the class data (keep the `sample_id`, `rep`, `split`, `ethanol_pct`, `sugar_pct` columns), rerun every cell, and fill in a **model report card × 3**.
2. NIR-B: cut the 2130–2150 nm edge. Does RMSECV improve or get worse? Answer with numbers.
3. Try PLS on the Raman spectra too (e.g. 400–1500 cm⁻¹, SNV) and compare its RMSECV with the single-peak internal-standard method.
4. What happens if plum wine (`split = domain`) is moved into the calibration set? Why is the proper fix “add more high-sugar standards” rather than adding this one bottle?
5. Pick one scenario — on-line distillery monitoring, customs screening of sealed bottles, or developing a new plum wine — and use your numbers to justify which instrument you would choose.
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
for i, c in enumerate(nb["cells"]):
    c["id"] = f"c{i:02d}"
    src = c["source"]
    c["source"] = [l + "\n" for l in src.split("\n")[:-1]] + [src.split("\n")[-1]]
p = os.path.join(OUT, "NBX_ethanol_nir_raman.en.ipynb")
json.dump(nb, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", p, len(cells), "cells")
