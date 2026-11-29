"""Write ../notebooks/NBX_ethanol_nir_raman.ipynb (plain JSON, no nbformat needed)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "notebooks")
os.makedirs(OUT, exist_ok=True)
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md("""
# NBX　酒精飲料乙醇定量：兩台 NIR × 785 nm Raman

食品分析實驗 · WX 選修實驗　｜　對應投影片：`labs/wx_ethanol_nir_raman/index.html`

本筆記本做四件事：
1. **Raman 內標法**：扣基線積分 880 cm⁻¹（乙醇）與 981 cm⁻¹（硫酸根內標），畫校正線、算 LOD，比較「峰高／面積／面積比」三種算法。
2. **NIR 單一波長**：試著只用一個波長定量，看它為什麼失敗。
3. **NIR PLS**（W13）：以 `sample_id` 分組交叉驗證選 LV、比較前處理、算 RMSEC／RMSECV／RMSEP／bias／R²／RPD。
4. **VIP 與適用範圍**（W14）：VIP 化學檢查、T² 判斷梅酒與未蒸餾啤酒是否超出範圍；最後把三種方法攤開比較。

> ⚠️ 內建的 CSV 是**教學模擬資料（非實測）**。做作業時，把三個檔案換成全班實際量到的資料（欄位格式相同）。
""")
code("""
import numpy as np, pandas as pd, matplotlib.pyplot as plt, os
from sklearn.cross_decomposition import PLSRegression
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
plt.rcParams['axes.unicode_minus'] = False

BASE = 'https://raw.githubusercontent.com/Tai-ShengYeh/food-analysis-lab/main/orange/'
def load(name):
    # 優先讀本機檔（同資料夾、../orange 或 ../data）；找不到再從 GitHub 下載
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
info = infoA            # 三個檔案的列順序相同
y = info['ethanol_pct'].values
groups = info['sample_id'].values
cal = (info['split'] == 'calibration').values
tst = (info['split'] == 'test').values
print(XR.shape, XA.shape, XB.shape)
info.drop_duplicates('sample_id')[['sample_id', 'split', 'ethanol_pct', 'sugar_pct', 'kind']]
""")

md("""
## 1　看光譜

NIR 的原始光譜幾乎全是水（1450 nm、1940 nm），所以畫「樣品 − 0 % 水」的差異光譜才看得到乙醇；Raman 則直接看得到 880 cm⁻¹。
""")
code("""
def mean_of(X, sid):
    return X[groups == sid].mean(0)
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
for sid, c in (('STD-10', 'tab:orange'), ('STD-20', 'tab:red'), ('UME', 'tab:green')):
    ax[0].plot(wlA, mean_of(XA, sid) - mean_of(XA, 'STD-00'), c=c, label=sid + ' − STD-00')
    dB = mean_of(XB, sid) - mean_of(XB, 'STD-00')
    dB[(wlB >= 1870) & (wlB <= 2010)] = np.nan          # 飽和區不畫
    ax[1].plot(wlB, dB, c=c, label=sid + ' − STD-00')
for sid, c in (('STD-00', 'tab:blue'), ('STD-10', 'tab:orange'), ('STD-20', 'tab:red'), ('BEER-raw', 'tab:brown')):
    ax[2].plot(rs, mean_of(XR, sid), c=c, label=sid)
ax[0].set(title='NIR-A 差異光譜', xlabel='nm', ylabel='ΔA'); ax[1].set(title='NIR-B 差異光譜', xlabel='nm')
ax[2].set(title='Raman 785 nm', xlabel='Raman shift (cm$^{-1}$)', ylabel='counts')
for a in ax: a.legend(fontsize=8)
plt.tight_layout(); plt.show()
""")

md("""
## 2　Raman 內標法

**同樣處理是前提**：所有標準品與樣品都取 8.00 mL＋2.00 mL 0.50 M Na₂SO₄ 定容 10 mL，所以 1.25 倍稀釋會互相抵消，校正線直接用原液濃度。

積分方式：在峰兩側各取一小段平均當基線端點，連一條直線扣掉，再加總（每點間隔 4 cm⁻¹）。
""")
code("""
step = rs[1] - rs[0]
def band_area(X, lo, hi, bl_lo, bl_hi):
    m1 = (rs >= bl_lo[0]) & (rs <= bl_lo[1]); m2 = (rs >= bl_hi[0]) & (rs <= bl_hi[1])
    y1, x1 = X[:, m1].mean(1), rs[m1].mean(); y2, x2 = X[:, m2].mean(1), rs[m2].mean()
    sel = (rs >= lo) & (rs <= hi)
    base = y1[:, None] + (y2 - y1)[:, None] * (rs[sel] - x1) / (x2 - x1)
    return (X[:, sel] - base).sum(1) * step

A880 = band_area(XR, 862, 902, (850, 857), (905, 912))     # 乙醇 C–C–O
A981 = band_area(XR, 968, 994, (950, 958), (1000, 1006))   # 硫酸根 ν1（內標）
H880 = XR[:, np.argmin(abs(rs - 880))]                     # 原始峰高（不扣基線、不除內標）

def rmse(e): return float(np.sqrt(np.mean(np.square(e))))
rows = []
for name, x in (('880 原始峰高', H880), ('扣基線面積（無內標）', A880), ('扣基線面積 ÷ 內標面積', A880 / A981)):
    slope, icpt = np.polyfit(y[cal], x[cal], 1)
    pred = (x - icpt) / slope
    fit = slope * y[cal] + icpt
    r2 = 1 - np.sum((x[cal] - fit) ** 2) / np.sum((x[cal] - x[cal].mean()) ** 2)
    syx = np.sqrt(np.sum((x[cal] - fit) ** 2) / (cal.sum() - 2))
    rows.append(dict(方法=name, 斜率=slope, 截距=icpt, R2=r2, LOD=3.3 * syx / slope,
                     RMSEP=rmse(pred[tst] - y[tst]), bias=float(np.mean(pred[tst] - y[tst])),
                     未蒸餾啤酒=pred[groups == 'BEER-raw'].mean(), 梅酒=pred[groups == 'UME'].mean()))
    if name.endswith('內標面積'):
        ratio, ratio_pred, ratio_coef = x, pred, (slope, icpt)
pd.DataFrame(rows).round(4)
""")
code("""
plt.figure(figsize=(5.5, 4))
plt.scatter(y[cal], ratio[cal], label='校正標準品')
xx = np.array([0, 20]); plt.plot(xx, ratio_coef[0] * xx + ratio_coef[1], c='tab:orange',
         label=f'y = {ratio_coef[0]:.4f}x {ratio_coef[1]:+.4f}')
plt.xlabel('乙醇 (% v/v)'); plt.ylabel('A880 / A981'); plt.legend(); plt.show()

# 高粱：先 1:5 稀釋（5.00 mL → 25.00 mL），所以 × 5
k = groups == 'KAOL-5x'
print('高粱稀釋液 %.2f %%  → 原酒 %.1f %% v/v（標示 58 %%）' % (ratio_pred[k].mean(), 5 * ratio_pred[k].mean()))
""")

md("""
## 3　NIR 單一波長（W07 的標準曲線做法）

取一個乙醇波長、減掉附近一個參考波長，當成「吸光度」畫標準曲線。看看測試集誤差多大、清酒與梅酒被估成多少。
""")
code("""
def univariate(X, wl, w_peak, w_ref):
    j, k = np.argmin(abs(wl - w_peak)), np.argmin(abs(wl - w_ref))
    a = X[:, j] - X[:, k]
    m, b = np.polyfit(y[cal], a[cal], 1)
    pred = (a - b) / m
    return dict(波長=f'{wl[j]:.0f} − {wl[k]:.0f} nm', RMSEP=rmse(pred[tst] - y[tst]),
                清酒=pred[groups == 'SAKE'].mean(), 梅酒=pred[groups == 'UME'].mean())
pd.DataFrame([dict(儀器='NIR-A', **univariate(XA, wlA, 1192, 1110)),
              dict(儀器='NIR-B', **univariate(XB, wlB, 1695, 1640))]).round(2)
""")

md("""
## 4　NIR PLS（W13）

* `PLSRegression(scale=True)`：和 Orange PLS 的 **Scale ✓** 一樣（autoscale）。
* 交叉驗證用 `LeaveOneGroupOut`，以 `sample_id` 分組：同一支的 3 次量測一起拿走，避免資料外洩。
* NIR-B 先排除 1870–2010 nm（水 1940 nm 飽和）。
* LV 選法：**RMSECV 與最小值相差 5 % 以內的最少 LV**。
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
        pre_tab.append(dict(儀器=ins, 前處理=pname, LV=pick_lv(cv), 最小RMSECV=cv.min()))
pd.DataFrame(pre_tab).round(3)
""")
code("""
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
for a, ins in zip(ax, SETS):
    X, wl = SETS[ins]
    rmsec = [rmse(PLSRegression(n_components=k).fit(X[cal], y[cal]).predict(X[cal]).ravel() - y[cal]) for k in range(1, 11)]
    a.plot(range(1, 11), rmsec, 'o-', label='RMSEC'); a.plot(range(1, 11), curves[(ins, 'raw')], 'o-', label='RMSECV')
    a.set(title=ins + '（raw）', xlabel='LV', ylabel='% v/v'); a.legend()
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
    card = dict(儀器=ins, 前處理=pname, LV=a,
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
**RPD 為什麼這麼高？** RPD ＝ SD(測試集) ÷ RMSEP。今天測試集從 4.5 % 到 19.5 %，SD 很大，RPD 自然被撐高——W13 說過：RPD 要和 RMSEP、bias、允收誤差一起看。
""")

md("""
## 5　VIP 化學檢查（W14）

三個檢查：VIP 不能全部一樣、mean(VIP²) 要等於 1、VIP 高的波段要對得上化學（乙醇 C–H、水 O–H）。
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
    if ins == 'NIR-B':                       # 在排除區斷開
        gap = np.where(np.diff(wl) > 15)[0][0] + 1
        wl = np.insert(wl, gap, np.nan); vv = np.insert(vv, gap, np.nan)
    plt.plot(wl, vv, '.-', c=c, label=f'{ins}　mean(VIP²)={np.mean(v**2):.3f}')
    print(ins, 'VIP 前 8 名波長：', SETS[ins][1][np.argsort(-v)[:8]])
plt.axhline(1, c='r', ls='--'); plt.xlabel('nm'); plt.ylabel('VIP'); plt.legend(); plt.show()
""")

md("""
## 6　適用範圍：T²（W14）

用和 PLS 相同數目的 PCA 成分建校正集模型；界限取「校正集留一樣品」T² 的 95 百分位（比公式界限更保守、也更直觀）。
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
        rows.append(dict(儀器=ins, 樣品=sid, T2=t2[m].mean(), 界限=lim, 超界限=t2[m].mean() > lim,
                         預測=yp[m].mean(), 標示=y[m][0]))
pd.DataFrame(rows).round(2)
""")

md("""
## 7　三方法比較
""")
code("""
cmp_rows = [dict(方法='Raman 內標面積比', RMSEP=rmse(ratio_pred[tst] - y[tst]), bias=np.mean(ratio_pred[tst] - y[tst]))]
for c in cards:
    cmp_rows.append(dict(方法=f"{c['儀器']} PLS（{c['LV']} LV）", RMSEP=c['RMSEP'], bias=c['bias']))
display(pd.DataFrame(cmp_rows).round(3))

ids = ['TST-05', 'TST-13', 'TST-17', 'BEER-raw', 'BEER-dist', 'SAKE', 'RICE', 'KAOL-5x', 'UME']
err = pd.DataFrame({'Raman': [ratio_pred[groups == s].mean() - y[groups == s][0] for s in ids],
                    'NIR-A': [models['NIR-A'][2][groups == s].mean() - y[groups == s][0] for s in ids],
                    'NIR-B': [models['NIR-B'][2][groups == s].mean() - y[groups == s][0] for s in ids]}, index=ids)
err.plot.bar(figsize=(10, 3.6)); plt.axhline(0, c='k', lw=.8); plt.ylabel('預測 − 參考 (% v/v)'); plt.show()
""")

md("""
## 8　作業與延伸

1. 換成全班資料（`sample_id`、`rep`、`split`、`ethanol_pct`、`sugar_pct` 欄位照舊），重跑全部儲存格，填 **model report card × 3**。
2. NIR-B：把 2130–2150 nm 的邊緣切掉，RMSECV 變好還是變差？用數字回答。
3. Raman 也做 PLS（例如 400–1500 cm⁻¹、SNV），跟內標單峰法比 RMSECV。
4. 把梅酒（`split = domain`）改成校正集的一部分會發生什麼事？為什麼正式做法是「加入更多高糖標準品」，而不是只加這一瓶？
5. 從「酒廠線上監測」「海關快篩封瓶酒」「梅酒新產品開發」選一個情境，用你的數字說明選哪台儀器。
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
for i, c in enumerate(nb["cells"]):
    c["id"] = f"c{i:02d}"
    src = c["source"]
    c["source"] = [l + "\n" for l in src.split("\n")[:-1]] + [src.split("\n")[-1]]
p = os.path.join(OUT, "NBX_ethanol_nir_raman.ipynb")
json.dump(nb, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", p, len(cells), "cells")
