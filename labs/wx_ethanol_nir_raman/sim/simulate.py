"""
WX 乙醇定量：兩台 NIR × 785 nm Raman —— 教學模擬資料產生器（只需 numpy）
Teaching simulation (NOT measured data). Generates Orange-ready CSVs and
the numbers shown on the slides (results.json).

Instruments
  NIR-A : 900–1700 nm   (DLP + InGaAs, e.g. InnoSpectra NIR-S-G1 class)
  NIR-B : 1350–2150 nm  (MEMS FT-NIR class)
  RAMAN : 785 nm excitation, 200–1800 cm-1

Run:  python simulate.py   -> ../data/*.csv, ../data/results.json
"""
import json, os
import numpy as np

rng = np.random.default_rng(20261129)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data")
os.makedirs(OUT, exist_ok=True)

def g(x, c, s):
    return np.exp(-0.5 * ((x - c) / s) ** 2)

def lor(x, c, hw):
    return 1.0 / (1.0 + ((x - c) / hw) ** 2)

# ------------------------------------------------------------------ samples
# (id, ethanol %v/v as measured, sugar %w/v, haze, fluorescence, split, label/ref, note)
S = []
ladder = [(0, 0), (2, 3), (4, 6), (6, 0), (8, 6), (10, 3), (12, 0),
          (14, 6), (16, 3), (18, 0), (20, 3)]
for e, s in ladder:
    S.append(dict(id=f"STD-{e:02d}", eth=e, ref=e, sugar=s, haze=0, fl=0,
                  split="calibration", kind="standard"))
S.append(dict(id="STD-00S", eth=0, ref=0, sugar=6, haze=0, fl=0, split="calibration", kind="standard"))
S.append(dict(id="STD-20S", eth=20, ref=20, sugar=6, haze=0, fl=0, split="calibration", kind="standard"))
for e, s in [(5, 3), (13, 0), (17, 6)]:
    S.append(dict(id=f"TST-{e:02d}", eth=e, ref=e, sugar=s, haze=0, fl=0, split="test", kind="standard"))
# commercial drinks: ref = label value (nominal); eth = "true" content (unknown to students)
S += [
    dict(id="BEER-raw",  eth=4.62, ref=4.5,  sugar=3.0, haze=1.0, fl=1.0, split="test",  kind="drink",
         name="淡色啤酒（除氣、未蒸餾）"),
    dict(id="BEER-dist", eth=4.58, ref=4.5,  sugar=0.0, haze=0.0, fl=0.0, split="test",  kind="drink",
         name="同一支啤酒（蒸餾後回定容）"),
    dict(id="SAKE",      eth=15.3, ref=15.0, sugar=3.5, haze=0.0, fl=0.25, split="test", kind="drink",
         name="清酒（標示 15%）"),
    dict(id="RICE",      eth=19.3, ref=19.5, sugar=0.0, haze=0.0, fl=0.10, split="test", kind="drink",
         name="米酒（標示 19.5%）"),
    dict(id="KAOL-5x",   eth=58.4/5, ref=58.0/5, sugar=0.0, haze=0.0, fl=0.0, split="test", kind="drink",
         name="高粱（標示 58%，稀釋 5 倍）"),
    dict(id="UME",       eth=11.8, ref=12.0, sugar=15.0, haze=0.2, fl=0.8, split="domain", kind="drink",
         name="梅酒（標示 12%，含糖約 15%）"),
]
NREP = 3

# ------------------------------------------------------------------ NIR model
def nir_pure(wl, T):
    shift = -0.45 * (T - 25.0)           # water band moves to shorter λ when warmer
    water = (0.020 * g(wl, 970, 30) + 0.045 * g(wl, 1190 + shift, 35)
             + 0.30 * g(wl, 1410 + shift, 30) + 1.25 * g(wl, 1455 + shift, 48)
             + 0.10 * g(wl, 1790, 120) + 5.0 * g(wl, 1935 + shift, 42)
             + 1.1 * g(wl, 2200, 120))
    eth = (0.010 * g(wl, 905, 15) + 0.070 * g(wl, 1192, 18) + 0.040 * g(wl, 1215, 15)
           + 0.40 * g(wl, 1415, 40) + 0.55 * g(wl, 1695, 15) + 0.40 * g(wl, 1730, 15)
           + 0.30 * g(wl, 1760, 15) + 0.10 * g(wl, 1910, 30) + 0.60 * g(wl, 2080, 35))
    sug = (0.005 * g(wl, 1200, 30) + 0.12 * g(wl, 1440, 50) + 0.03 * g(wl, 1580, 40)
           + 0.03 * g(wl, 1720, 30) + 0.15 * g(wl, 2085, 45))
    return water, eth, sug

def nir_spectrum(wl, smp, noise, stray, rng, T):
    e = smp["eth"] / 100.0
    s = smp["sugar"]
    water, eth, sug = nir_pure(wl, T)
    wfrac = 1.0 - e - 0.0062 * s
    # small ethanol–water H-bond non-ideality: shifts/broadens the water band a bit
    nonideal = 0.06 * e * (1 - e) * 4 * g(wl, 1470, 40)
    L = rng.normal(1.0, 0.004)                 # cuvette pathlength / seating (±0.4 %)
    A = L * (wfrac * water * (1 - 0.003 * (T - 25)) + e * eth + (s / 10.0) * sug + nonideal)
    A += smp["haze"] * (0.02 + 0.00002 * (wl - wl[0]))         # haze/residual bubbles
    A += rng.normal(0, 0.008) + rng.normal(0, 0.012) * (wl - wl.mean()) / 800.0  # repacking
    A_obs = -np.log10(10 ** (-A) + stray)                       # stray light -> saturation
    edge = 1 + 2.5 * g(wl, wl[-1], 40) + 1.5 * g(wl, wl[0], 30)  # detector edges are noisier
    return A_obs + rng.normal(0, noise, wl.size) * edge

instruments = {
    "NIR-A": dict(wl=np.round(np.linspace(900, 1700, 81), 1), noise=0.0012, stray=0.002,
                  label="NIR-A 900–1700 nm"),
    "NIR-B": dict(wl=np.round(np.linspace(1350, 2150, 81), 1), noise=0.0009, stray=0.003,
                  label="NIR-B 1350–2150 nm"),
}

# ------------------------------------------------------------------ Raman model
RS = np.arange(200, 1802, 4.0)
IS_DIL = 10.0 / 8.0          # 8.00 mL sample + 2.00 mL 0.50 M Na2SO4 -> 10.00 mL

def raman_spectrum(smp, rng):
    # standards AND drinks get the same treatment: 8.00 mL + 2.00 mL IS stock
    e = smp["eth"] / 100.0 / IS_DIL
    s = smp["sugar"] / IS_DIL
    fl = smp["fl"]
    w = 1 - e - 0.0062 * s
    eth = (2000 * lor(RS, 433, 12) + 10000 * lor(RS, 882, 9) + 3500 * lor(RS, 1052, 11)
           + 2800 * lor(RS, 1095, 11) + 1200 * lor(RS, 1276, 12) + 4000 * lor(RS, 1454, 14))
    wat = 600 * g(RS, 1640, 40) + 800 * g(RS, 560, 140)
    sug = 3 * (60 * lor(RS, 832, 9) + 40 * lor(RS, 920, 10) + 90 * lor(RS, 1062, 12)
                + 80 * lor(RS, 1126, 12) + 50 * lor(RS, 1460, 14) + 50 * lor(RS, 520, 12))
    so4 = 0.10 * (40000 * lor(RS, 981, 5) + 6000 * lor(RS, 452, 10) + 4000 * lor(RS, 618, 10))
    P = rng.normal(1.0, 0.07)                        # laser power / focus / cuvette position
    sig = P * (e * eth + w * wat + (s / 10.0) * sug + so4) * 3.0   # counts at chosen t_int
    fluo = fl * 9000 * (0.35 + np.exp(-(RS - 200) / 900.0))         # broad fluorescence
    bg = 400 + 0.15 * RS * 0                                         # residual offset
    mean = sig + fluo + bg
    counts = rng.poisson(np.clip(mean, 0, None)).astype(float) + rng.normal(0, 25, RS.size)
    return counts - 400.0     # dark-subtracted

# ------------------------------------------------------------------ helpers
def snv(X):
    return (X - X.mean(1, keepdims=True)) / X.std(1, ddof=1, keepdims=True)

def sg_deriv(X, win=7, poly=2):
    half = win // 2
    x = np.arange(-half, half + 1)
    A = np.vander(x, poly + 1, increasing=True)
    coef = np.linalg.pinv(A)[1]          # first derivative coefficients
    Xp = np.pad(X, ((0, 0), (half, half)), mode="edge")
    return np.array([np.convolve(r, coef[::-1], mode="valid") for r in Xp])

def pls1_fit(X, y, ncomp, scale=True):
    mx, my = X.mean(0), y.mean()
    sx = X.std(0, ddof=1) if scale else np.ones(X.shape[1])
    sx[sx == 0] = 1
    Xc, yc = (X - mx) / sx, y - my
    W, P, Q, Tm = [], [], [], []
    for _ in range(ncomp):
        w = Xc.T @ yc; w /= np.linalg.norm(w)
        t = Xc @ w; tt = t @ t
        p = Xc.T @ t / tt; q = yc @ t / tt
        Xc = Xc - np.outer(t, p); yc = yc - q * t
        W.append(w); P.append(p); Q.append(q); Tm.append(t)
    W, P, Q, Tm = map(np.array, (W, P, Q, Tm))
    B = W.T @ np.linalg.inv(P @ W.T) @ Q
    return dict(mx=mx, my=my, sx=sx, B=B, W=W, Q=Q, T=Tm)

def pls1_pred(m, X):
    return ((X - m["mx"]) / m["sx"]) @ m["B"] + m["my"]

def vip(m):
    W, Q, T = m["W"], m["Q"], m["T"]
    ssy = Q ** 2 * (T ** 2).sum(1)
    Wn = (W / np.linalg.norm(W, axis=1, keepdims=True)) ** 2
    J = W.shape[1]
    return np.sqrt(J * (ssy[:, None] * Wn).sum(0) / ssy.sum())

def rmse(e):
    return float(np.sqrt(np.mean(np.square(e))))

def group_cv(X, y, groups, ncomp):
    yp = np.zeros_like(y)
    for gname in np.unique(groups):
        te = groups == gname
        m = pls1_fit(X[~te], y[~te], ncomp)
        yp[te] = pls1_pred(m, X[te])
    return yp

def pca_t2q(Xcal, Xnew, k):
    mu = Xcal.mean(0)
    U, s, Vt = np.linalg.svd(Xcal - mu, full_matrices=False)
    n = Xcal.shape[0]
    lam = s ** 2 / (n - 1)
    P = Vt[:k].T
    def stats(X):
        T = (X - mu) @ P
        R = (X - mu) - T @ P.T
        return (T ** 2 / lam[:k]).sum(1), (R ** 2).sum(1)
    t2c, qc = stats(Xcal)
    # Jackson–Mudholkar Q limit (95 %)
    th = [np.sum(lam[k:] ** i) for i in (1, 2, 3)]
    h0 = 1 - 2 * th[0] * th[2] / (3 * th[1] ** 2)
    z = 1.6449
    qlim = th[0] * (z * np.sqrt(2 * th[1] * h0 ** 2) / th[0] + 1
                    + th[1] * h0 * (h0 - 1) / th[0] ** 2) ** (1 / h0)
    t2n, qn = stats(Xnew)
    return dict(t2_cal=t2c, q_cal=qc, t2_new=t2n, q_new=qn, qlim=float(qlim),
                q95_empirical=float(np.percentile(qc, 95)))

# ------------------------------------------------------------------ generate
rows = {k: [] for k in ("NIR-A", "NIR-B", "RAMAN")}
meta = []
for smp in S:
    for r in range(1, NREP + 1):
        T = rng.normal(24.5, 0.9)
        for key, ins in instruments.items():
            rows[key].append(nir_spectrum(ins["wl"], smp, ins["noise"], ins["stray"], rng, T))
        rows["RAMAN"].append(raman_spectrum(smp, rng))
        meta.append((smp["id"], r, smp["split"], smp["ref"], smp["sugar"], smp["kind"]))

meta_ids = np.array([m[0] for m in meta])
split = np.array([m[2] for m in meta])
yref = np.array([m[3] for m in meta], float)

def write_csv(fname, instr, X, axis):
    with open(os.path.join(OUT, fname), "w", encoding="utf-8", newline="") as f:
        head = ["mD#sample_id", "mD#instrument", "mD#rep", "mD#split", "mC#sugar_pct",
                "mD#kind", "cC#ethanol_pct"] + [f"{v:g}" for v in axis]
        f.write(",".join(head) + "\n")
        for (sid, rep, sp, ref, sug, kind), x in zip(meta, X):
            vals = [sid, instr, str(rep), sp, f"{sug:g}", kind, f"{ref:.3f}"]
            vals += [f"{v:.5f}" if instr != "RAMAN_785" else f"{v:.1f}" for v in x]
            f.write(",".join(vals) + "\n")

XA, XB, XR = (np.array(rows[k]) for k in ("NIR-A", "NIR-B", "RAMAN"))
write_csv("wx_ethanol_nirA.csv", "NIR-A_900-1700_demo", XA, instruments["NIR-A"]["wl"])
write_csv("wx_ethanol_nirB.csv", "NIR-B_1350-2150_demo", XB, instruments["NIR-B"]["wl"])
write_csv("wx_ethanol_raman.csv", "RAMAN_785", XR, RS)

res = {}
cal, tst = split == "calibration", split == "test"
in_dom_test = tst & ~np.isin(meta_ids, ["BEER-raw"])   # NIR RMSEP set decided below

# ------------------------------------------------------------------ NIR analysis
for key, X in (("NIR-A", XA), ("NIR-B", XB)):
    wl = instruments[key]["wl"]
    keep = np.ones(wl.size, bool)
    if key == "NIR-B":
        keep &= ~((wl >= 1870) & (wl <= 2010))         # saturated water band
    Xk = X[:, keep]; wlk = wl[keep]
    pre = {"raw": Xk, "SNV": snv(Xk), "SG1": sg_deriv(Xk)}
    out = {"excluded": "1870–2010 nm" if key == "NIR-B" else "—", "pre": {}}
    for pname, Xp in pre.items():
        cv = []
        for a in range(1, 11):
            yp = group_cv(Xp[cal], yref[cal], meta_ids[cal], a)
            cv.append(rmse(yp - yref[cal]))
        best = int(np.argmin(cv)) + 1
        # parsimony: first LV within 5 % of the minimum
        for a in range(1, 11):
            if cv[a - 1] <= 1.05 * min(cv):
                best = a; break
        out["pre"][pname] = dict(rmsecv=[round(v, 4) for v in cv], best=best,
                                 min=round(min(cv), 4))
    pbest = min(out["pre"], key=lambda p: out["pre"][p]["min"])
    a = out["pre"][pbest]["best"]
    Xp = pre[pbest]
    m = pls1_fit(Xp[cal], yref[cal], a)
    rmsec = [rmse(pls1_pred(pls1_fit(Xp[cal], yref[cal], k), Xp[cal]) - yref[cal]) for k in range(1, 11)]
    ycv = group_cv(Xp[cal], yref[cal], meta_ids[cal], a)
    ypt = pls1_pred(m, Xp)
    test_ids = [s["id"] for s in S if s["split"] == "test"]
    tsel = np.isin(meta_ids, test_ids)
    e = ypt[tsel] - yref[tsel]
    sd = float(np.std(yref[tsel], ddof=1))
    per = {}
    for sid in [s["id"] for s in S if s["split"] != "calibration"]:
        sel = meta_ids == sid
        per[sid] = dict(pred=[round(float(v), 2) for v in ypt[sel]],
                        mean=round(float(ypt[sel].mean()), 2), ref=float(yref[sel][0]))
    # single-wavelength (univariate) attempt
    uni_wl = 1695.0 if key == "NIR-B" else 1192.0
    j = int(np.argmin(np.abs(wl - uni_wl)))
    xa = X[:, j] - X[:, int(np.argmin(np.abs(wl - (1640.0 if key == "NIR-B" else 1110.0))))]
    c = np.polyfit(yref[cal], xa[cal], 1)
    yu = (xa - c[1]) / c[0]
    eu = yu[tsel] - yref[tsel]
    v = vip(m)
    out.update(best_pre=pbest, lv=a, rmsec=round(rmse(ycv * 0 + pls1_pred(m, Xp[cal]) - yref[cal]), 3),
               rmsec_curve=[round(v_, 4) for v_ in rmsec],
               rmsecv=round(rmse(ycv - yref[cal]), 3), rmsep=round(rmse(e), 3),
               bias=round(float(e.mean()), 3),
               r2=round(1 - float(np.sum(e ** 2) / np.sum((yref[tsel] - yref[tsel].mean()) ** 2)), 3),
               sd_test=round(sd, 2), rpd=round(sd / rmse(e), 2), per_sample=per,
               univariate=dict(wl=float(wl[j]), rmsep=round(rmse(eu), 3), bias=round(float(eu.mean()), 3),
                               ume=round(float(yu[meta_ids == "UME"].mean()), 2),
                               sake=round(float(yu[meta_ids == "SAKE"].mean()), 2)),
               vip=dict(wl=[float(x) for x in wlk], vip=[round(float(x), 3) for x in v],
                        b=[round(float(x), 4) for x in m["B"]],
                        mean_vip2=round(float(np.mean(v ** 2)), 4),
                        top=[float(x) for x in wlk[np.argsort(-v)[:8]]]),
               cv_pred=[[float(r), round(float(p), 3)] for r, p in zip(yref[cal], ycv)],
               test_pred=[[sid, float(r), round(float(p), 3)] for sid, r, p in
                          zip(meta_ids[tsel], yref[tsel], ypt[tsel])])
    dom = pca_t2q(Xp[cal], Xp, a)
    # honest limits: leave-one-sample-out T2/Q of the calibration samples
    t2cv, qcv = [], []
    for gname in np.unique(meta_ids[cal]):
        te = meta_ids[cal] == gname
        d = pca_t2q(Xp[cal][~te], Xp[cal][te], a)
        t2cv += list(d["t2_new"]); qcv += list(d["q_new"])
    dom["qlim"] = float(np.percentile(qcv, 95)); dom["t2lim"] = float(np.percentile(t2cv, 95))
    out["domain"] = {sid: dict(t2=round(float(dom["t2_new"][meta_ids == sid].mean()), 2),
                               q=float(f"{dom['q_new'][meta_ids == sid].mean():.4g}"))
                     for sid in ["TST-05", "TST-13", "TST-17", "SAKE", "RICE", "KAOL-5x", "BEER-raw", "BEER-dist", "UME"]}
    out["domain"]["qlim"] = float(f"{dom['qlim']:.4g}")
    out["domain"]["t2lim"] = round(dom["t2lim"], 2)
    out["domain"]["k"] = a
    res[key] = out

# ------------------------------------------------------------------ Raman analysis
def band_area(X, lo, hi, bl_lo, bl_hi):
    def mean_in(a, b):
        sel = (RS >= a) & (RS <= b)
        return X[:, sel].mean(1), RS[sel].mean()
    y1, x1 = mean_in(*bl_lo); y2, x2 = mean_in(*bl_hi)
    sel = (RS >= lo) & (RS <= hi)
    base = y1[:, None] + (y2 - y1)[:, None] * (RS[sel] - x1) / (x2 - x1)
    return (X[:, sel] - base).sum(1) * 4.0

A880 = band_area(XR, 862, 902, (850, 857), (905, 912))
A981 = band_area(XR, 968, 994, (950, 958), (1000, 1006))
H880 = XR[:, np.argmin(np.abs(RS - 880))]
ratio = A880 / A981
conc_final = yref          # same dilution for standards and samples -> cancels
rm = {}
for name, xv in (("ratio", ratio), ("no_IS", A880), ("raw_height", H880)):
    c = np.polyfit(conc_final[cal], xv[cal], 1)
    pred_final = (xv - c[1]) / c[0]
    kinds = np.array([m[5] for m in meta])
    pred = pred_final
    test_ids = [s["id"] for s in S if s["split"] == "test"]
    tsel = np.isin(meta_ids, test_ids)
    e = pred[tsel] - yref[tsel]
    fit = np.polyval(c, conc_final[cal])
    ss = 1 - np.sum((xv[cal] - fit) ** 2) / np.sum((xv[cal] - xv[cal].mean()) ** 2)
    sres = np.sqrt(np.sum((xv[cal] - fit) ** 2) / (cal.sum() - 2))
    blank = xv[cal & (conc_final == 0)]
    rm[name] = dict(slope=float(f"{c[0]:.5g}"), intercept=float(f"{c[1]:.4g}"), r2=round(float(ss), 4),
                    rmsep=round(rmse(e), 3), bias=round(float(e.mean()), 3),
                    lod=round(float(3.3 * sres / c[0]), 2),
                    per={sid: dict(mean=round(float(pred[meta_ids == sid].mean()), 2),
                                   sd=round(float(pred[meta_ids == sid].std(ddof=1)), 2),
                                   ref=float(yref[meta_ids == sid][0]))
                         for sid in [s["id"] for s in S if s["split"] != "calibration"]},
                    points=[[round(float(cf), 3), round(float(v), 4)] for cf, v, cl in
                            zip(conc_final, xv, cal) if cl])
res["RAMAN"] = rm
res["RAMAN"]["IS_dilution"] = IS_DIL
# Raman-PLS for comparison (SNV, 830–1500 cm-1 window)
selR = (RS >= 400) & (RS <= 1500)
XRp = snv(XR[:, selR])
cvR = [rmse(group_cv(XRp[cal], yref[cal] / np.where(True, 1, 1), meta_ids[cal], a) - yref[cal]) for a in range(1, 9)]
res["RAMAN"]["pls_rmsecv"] = [round(v, 3) for v in cvR]

# mean spectra for plotting
def mean_spec(X, sid):
    return [round(float(v), 4) for v in X[meta_ids == sid].mean(0)]
res["plot"] = {
    "nirA_wl": [float(x) for x in instruments["NIR-A"]["wl"]],
    "nirB_wl": [float(x) for x in instruments["NIR-B"]["wl"]],
    "rs": [float(x) for x in RS],
    "nirA": {sid: mean_spec(XA, sid) for sid in ["STD-00", "STD-10", "STD-20", "UME"]},
    "nirB": {sid: mean_spec(XB, sid) for sid in ["STD-00", "STD-10", "STD-20", "UME"]},
    "raman": {sid: [round(float(v), 1) for v in XR[meta_ids == sid].mean(0)]
              for sid in ["STD-00", "STD-10", "STD-20", "BEER-raw", "BEER-dist"]},
}
res["samples"] = [{k: v for k, v in s.items()} for s in S]
with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ console summary
for key in ("NIR-A", "NIR-B"):
    r = res[key]
    print(key, "best", r["best_pre"], "LV", r["lv"], "RMSEC", r["rmsec"], "RMSECV", r["rmsecv"],
          "RMSEP", r["rmsep"], "bias", r["bias"], "R2", r["r2"], "RPD", r["rpd"])
    print("   pre:", {p: (v["best"], v["min"]) for p, v in r["pre"].items()})
    print("   univariate", r["univariate"])
    print("   VIP top", r["vip"]["top"], "mean VIP2", r["vip"]["mean_vip2"])
    print("   per-sample", {k: (v["mean"], v["ref"]) for k, v in r["per_sample"].items()})
    print("   domain", r["domain"])
for name in ("ratio", "no_IS", "raw_height"):
    r = res["RAMAN"][name]
    print("RAMAN", name, "R2", r["r2"], "RMSEP", r["rmsep"], "bias", r["bias"], "LOD", r["lod"],
          {k: (v["mean"], v["sd"], v["ref"]) for k, v in r["per"].items()})
print("RAMAN PLS RMSECV", res["RAMAN"]["pls_rmsecv"])
