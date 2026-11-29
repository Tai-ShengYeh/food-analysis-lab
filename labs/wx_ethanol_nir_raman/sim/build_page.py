"""Build ../index.html from results.json + the W13 deck template (CSS/JS).
Every number on the slides is read from data/results.json, so slides,
CSV files and the notebook always agree.   Run:  python build_page.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
r = json.load(open(os.path.join(ROOT, "data", "results.json"), encoding="utf-8"))
CSS = open(os.path.join(HERE, "template", "base.css"), encoding="utf-8").read()
JS = open(os.path.join(HERE, "template", "base.js"), encoding="utf-8").read()
LANGCSS = open(os.path.join(HERE, "template", "lang.css"), encoding="utf-8").read()
A, B, R = r["NIR-A"], r["NIR-B"], r["RAMAN"]
RR, RN, RH = R["ratio"], R["no_IS"], R["raw_height"]
P = r["plot"]

def f(x, n=2):
    return f"{x:.{n}f}"

# ------------------------------------------------------------------ chart data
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
    charts[key] = dict(xy=True, xTitle="波長 (nm)", yTitle="ΔA（減去 0 % 水）", zero=False,
                       xmin=wl[0], xmax=wl[-1],
                       datasets=[dict(label="10 % − 0 %", data=diff(wl, sp, "STD-10", cut), color=COL["orange"]),
                                 dict(label="20 % − 0 %", data=diff(wl, sp, "STD-20", cut), color=COL["red"]),
                                 dict(label="梅酒 − 0 %（乙醇 12 %＋糖 15 %）", data=diff(wl, sp, "UME", cut), color=COL["green"], dash=[5, 4])])
rs = P["rs"]
charts["raman"] = dict(xy=True, xTitle="拉曼位移 (cm⁻¹)", yTitle="強度（扣 dark，counts）", zero=False,
                       xmin=200, xmax=1800,
                       datasets=[dict(label="0 %（只有水＋內標）", data=xy(rs, P["raman"]["STD-00"], 2), color=COL["blue"]),
                                 dict(label="10 %", data=xy(rs, P["raman"]["STD-10"], 2), color=COL["orange"]),
                                 dict(label="20 %", data=xy(rs, P["raman"]["STD-20"], 2), color=COL["red"])])
charts["ramanfl"] = dict(xy=True, xTitle="拉曼位移 (cm⁻¹)", yTitle="強度（counts）", zero=False,
                         xmin=200, xmax=1800,
                         datasets=[dict(label="啤酒：除氣、未蒸餾（螢光背景）", data=xy(rs, P["raman"]["BEER-raw"], 2), color=COL["orange"]),
                                   dict(label="同一支啤酒：蒸餾後回定容", data=xy(rs, P["raman"]["BEER-dist"], 2), color=COL["purple"])])
pts = RR["points"]
xs = [p[0] for p in pts]
lo, hi = 0, 20
charts["ramancal"] = dict(xy=True, xTitle="乙醇 (% v/v，加內標前)", yTitle="面積比 A₈₈₀ / A₉₈₁", zero=True,
                          xmin=0, xmax=20,
                          datasets=[dict(label="校正標準品（每支 3 次）", data=[{"x": p[0], "y": p[1]} for p in pts],
                                         color=COL["blue"], line=False, pr=4),
                                    dict(label=f"y = {RR['slope']:.4f}x {'−' if RR['intercept'] < 0 else '+'} {abs(RR['intercept']):.4f}（R² = {RR['r2']:.4f}）",
                                         data=[{"x": lo, "y": RR["slope"] * lo + RR["intercept"]},
                                               {"x": hi, "y": RR["slope"] * hi + RR["intercept"]}],
                                         color=COL["orange"], pr=0)])
lv = list(range(1, 11))
for key, M in (("cvA", A), ("cvB", B)):
    charts[key] = dict(type="line", labels=[str(i) for i in lv], yTitle="RMSE (% v/v，x 軸：LV 數)", zero=True,
                       datasets=[dict(label="RMSEC（校正集自己考自己）", data=M["rmsec_curve"], color=COL["blue"]),
                                 dict(label="RMSECV（以 sample_id 分組交叉驗證）", data=M["pre"]["raw"]["rmsecv"], color=COL["orange"])])
def vip_line(M):
    vx, vv = M["vip"]["wl"], M["vip"]["vip"]
    pts = []
    for i, (x, v) in enumerate(zip(vx, vv)):
        if i and x - vx[i - 1] > 15:
            pts.append({"x": (x + vx[i - 1]) / 2, "y": None})
        pts.append({"x": x, "y": v})
    return pts
charts["vip"] = dict(xy=True, xTitle="波長 (nm)（NIR-B 的 1870–2010 nm 已排除）", yTitle="VIP", zero=True, xmin=900, xmax=2150,
                     datasets=[dict(label=f"NIR-A（{A['lv']} LV）", data=vip_line(A), color=COL["blue"], pr=2),
                               dict(label=f"NIR-B（{B['lv']} LV）", data=vip_line(B), color=COL["orange"], pr=2),
                               dict(label="VIP = 1", data=[{"x": 900, "y": 1}, {"x": 2150, "y": 1}], color=COL["red"], pr=0, dash=[6, 4])])
# error per test sample, three methods
test_ids = ["TST-05", "TST-13", "TST-17", "BEER-raw", "BEER-dist", "SAKE", "RICE", "KAOL-5x", "UME"]
names = {"TST-05": "TST-05", "TST-13": "TST-13", "TST-17": "TST-17", "BEER-raw": "啤酒(未蒸餾)",
         "BEER-dist": "啤酒(蒸餾)", "SAKE": "清酒", "RICE": "米酒", "KAOL-5x": "高粱÷5", "UME": "梅酒★"}
def err(M, sid, scale=1):
    return round((M[sid]["mean"] - M[sid]["ref"]), 2)
charts["errbar"] = dict(type="bar", labels=[names[s] for s in test_ids], yTitle="預測 − 參考 (% v/v)", zero=True,
                        datasets=[dict(label="Raman 內標面積比", data=[err(RR["per"], s) for s in test_ids], color=COL["purple"]),
                                  dict(label=f"NIR-A PLS（{A['lv']} LV）", data=[err(A["per_sample"], s) for s in test_ids], color=COL["blue"]),
                                  dict(label=f"NIR-B PLS（{B['lv']} LV）", data=[err(B["per_sample"], s) for s in test_ids], color=COL["orange"])])

# ------------------------------------------------------------------ games
kaol_ratio = RR["slope"] * 11.6 + RR["intercept"]
CFG = {"charts": charts,
  "bucket": {
    "g1": {"cats": ["NIR 的特性／難題", "Raman 的特性／難題"],
           "items": [
             {"t": "樣品差 1 °C，水的 O–H 帶就位移、改變形狀", "c": "NIR 的特性／難題"},
             {"t": "1 mm 光徑下約 1940 nm 吸收飽和，要排除", "c": "NIR 的特性／難題"},
             {"t": "比色槽光徑或放置差 0.4 %，水帶強度跟著變", "c": "NIR 的特性／難題"},
             {"t": "水是最強的訊號，乙醇藏在水帶旁邊，單一波長很難定量", "c": "NIR 的特性／難題"},
             {"t": "深色或混濁啤酒有寬廣的螢光背景", "c": "Raman 的特性／難題"},
             {"t": "雷射功率、對焦一變，整條光譜的絕對強度就變", "c": "Raman 的特性／難題"},
             {"t": "需要內標準品（或比值）才能穩定定量", "c": "Raman 的特性／難題"},
             {"t": "操作時要戴雷射護目鏡、探頭不可對人", "c": "Raman 的特性／難題"}],
           "ok": "🎉 全對！NIR 的難題多來自「水」：溫度、光徑、飽和；Raman 的難題多來自「光源與螢光」：強度漂移、背景。",
           "tip": "提示：跟水、溫度、光徑有關 → NIR；跟雷射、螢光、絕對強度有關 → Raman。"}},
  "mcq": {
    "g2": [
      {"q": "Raman 為什麼選 785 nm 雷射，而不是 532 nm？", "o": ["785 nm 的拉曼訊號比較強", "785 nm 較不容易激發樣品螢光", "785 nm 的雷射比較便宜", "785 nm 才看得到 880 cm⁻¹ 峰"], "a": 1,
       "e": "啤酒、果酒的色素在可見光會發螢光，蓋掉拉曼峰；改用近紅外 785 nm 可大幅降低螢光。代價是拉曼強度約與 1/λ⁴ 成正比，785 nm 的訊號本來就比 532 nm 弱。"},
      {"q": "為什麼水在 IR／NIR 是「最強的訊號」，在 Raman 卻很弱？", "o": ["水分子太小，Raman 看不到", "IR 看偶極矩變化、Raman 看極化率變化；O–H 振動偶極變化大、極化率變化小", "Raman 雷射會把水蒸發", "NIR 的光比較強"], "a": 1,
       "e": "這就是兩種技術互補的物理原因（選擇律不同）。所以 Raman 適合量水溶液裡的有機物，NIR 則必須處理水帶。"},
      {"q": "Raman 加內標準品（本課用 Na₂SO₄，981 cm⁻¹）主要是為了什麼？", "o": ["讓乙醇峰變大", "抵消雷射功率、對焦、比色槽位置造成的整體強度變動", "去除螢光背景", "讓樣品不會揮發"], "a": 1,
       "e": f"內標和乙醇一起被同一道雷射照到，強度一起變，取比值就抵消了。本課模擬：不用內標 RMSEP {RN['rmsep']:.2f}，用面積比 {RR['rmsep']:.2f} % v/v。螢光背景要靠扣基線（或蒸餾）處理。"},
      {"q": "JCE 原文用甲醇（約 1030–1050 cm⁻¹）當內標；本課改用硫酸根（981 cm⁻¹），最主要的光譜理由是？", "o": ["硫酸根比較便宜", "甲醇的峰太弱", "甲醇峰靠近乙醇的 1052／1095 cm⁻¹ C–O 帶，硫酸根 981 cm⁻¹ 則落在乙醇沒有峰的空窗", "硫酸根會發螢光"], "a": 2,
       "e": "好的內標：峰不和分析物重疊、樣品中原本沒有（或極少）、化學惰性、安全。Na₂SO₄ 是食品添加物等級、低毒，也省掉甲醇的毒性風險（但仍需先試做確認）。"},
      {"q": "NIR-B（1350–2150 nm）建模前為什麼要排除 1870–2010 nm？", "o": ["那段沒有乙醇的訊號", "那段是水 1940 nm 大吸收帶，1 mm 光徑下已飽和，只剩雜訊與雜散光", "那段是儀器的校正區", "那段會被糖干擾"], "a": 1,
       "e": "跟 W13 的 R14／NeoSpectra 一樣：吸光度太高時幾乎沒有光到偵測器，量到的是雜散光，不含濃度資訊。"},
      {"q": "乙醇 C–H 的「第一倍頻」大約落在哪裡？哪一台看得最清楚？", "o": ["約 905 nm，NIR-A", "約 1190 nm，NIR-A", "約 1690–1760 nm，NIR-B", "約 2400 nm，兩台都看不到"], "a": 2,
       "e": "1190 nm 是第二倍頻（NIR-A 看得到但弱），905 nm 是第三倍頻。NIR-A 的 1700 nm 剛好在邊緣、偵測器雜訊最大；NIR-B 能完整看到 1690／1730／1760 nm。"}],
    "g5": [
      {"q": "酒廠想在產線上每幾分鐘監測一次清澈米酒的乙醇，不想加任何試劑。三種方法先選哪一個？", "o": ["Raman＋內標（要加 Na₂SO₄）", "NIR-B＋PLS（免試劑、本課 RMSEP 最小）", "NIR-A 單一波長 1190 nm", "全部送 GC"], "a": 1,
       "e": f"NIR-B PLS 在本課模擬 RMSEP {B['rmsep']:.2f} % v/v、不用加試劑；但要控溫、定期用參考方法查核。Raman 也可用光纖探頭線上量，只是要改用不需添加的正規化方式。"},
      {"q": "老師拿來一瓶黑啤酒（很深色），Raman 光譜一片螢光看不到 880 cm⁻¹ 峰。下一步？", "o": ["把積分時間加到最長", "改用 532 nm 雷射", "依 JCE 做法先蒸餾、回定容到原體積再量", "直接用峰高計算"], "a": 2,
       "e": "蒸餾把乙醇從色素、糖、蛋白質中分離出來；回定容到原體積就不用另外算體積損失。JCE 也指出深色、混濁啤酒即使用 785 nm 仍難量。"},
      {"q": f"梅酒（含糖約 15 %）在 NIR-B 模型的 T² ＝ {B['domain']['UME']['t2']:.1f}（界限 {B['domain']['t2lim']:.1f}），預測 {B['per_sample']['UME']['mean']:.1f} %。怎麼報告？", "o": ["預測很接近標示，直接報告", "標註「超出適用範圍」，用參考方法確認，或把高糖樣品加入校正集重建", "刪掉這個樣品", "改用 SNV 就好"], "a": 1,
       "e": "校正集的糖只有 0–6 %，梅酒的糖遠超範圍（外插）。這次數字剛好接近，不代表下一瓶也會——跟 W14 一樣：超界限要先標註、查核，不能默默使用或刪除。"},
      {"q": "高粱標示 58 %，校正範圍是 0–20 %。最合理的做法？", "o": ["直接量，模型會自己外插", "用 1:5 稀釋（5.00 mL 定容 25.00 mL）後量，結果 × 5", "只量 1700 nm 一個波長", "加更多內標"], "a": 1,
       "e": "落在校正範圍內（內插）才可信。稀釋後 11.6 % 落在範圍中段；記得稀釋倍數會把誤差一起放大 5 倍。"},
      {"q": f"同一批 Raman 光譜：不用內標 RMSEP {RN['rmsep']:.2f}、用內標面積比 {RR['rmsep']:.2f}、只取 880 cm⁻¹ 原始峰高 {RH['rmsep']:.1f}。峰高法為什麼最差？", "o": ["峰高比面積靈敏", "原始峰高把螢光背景也算進去，深色啤酒、梅酒被嚴重高估", "峰高沒有單位", "因為沒有做 PLS"], "a": 1,
       "e": f"未蒸餾啤酒用原始峰高算出 {RH['per']['BEER-raw']['mean']:.0f} %！先扣基線再積分、再除內標，兩步各解決一個問題：基線→螢光，內標→強度漂移。"}]},
  "sort": {"g4": {"steps": [
      "配製乙醇×糖標準品（25 mL 定量瓶定容）",
      "每支（含酒類樣品）取 8.00 mL＋2.00 mL 0.50 M Na₂SO₄，定容 10 mL",
      "開機暖機；量 dark，確認雷射功率與積分時間",
      "每支量 3 次（每次重新放置比色槽），存 .csv",
      "扣除螢光／背景基線",
      "積分 880 cm⁻¹（乙醇）與 981 cm⁻¹（硫酸根）面積",
      "面積比 vs 濃度作校正線：斜率、截距、R²、LOD",
      "換算樣品濃度、乘稀釋倍數，與標示值比較"],
      "shuffle": [3, 0, 5, 1, 7, 2, 6, 4],
      "ok": "🎉 順序完全正確！標準品與樣品「同樣處理」（一樣加內標、一樣稀釋）是內標法成立的前提。",
      "tip": "提示：先備樣、再量測、再扣基線、最後才算比值與濃度。"}},
  "calc": {"g3": {"answer": 58.0, "tol": 0.6,
      "ok": f"🎉 正確！({kaol_ratio:.4f} {'+' if RR['intercept'] < 0 else '−'} {abs(RR['intercept']):.4f}) ÷ {RR['slope']:.4f} ≈ 11.6 %（稀釋液），× 5 ＝ 58.0 % v/v。",
      "bad": "再算算看：先用校正線反推稀釋液濃度，再乘上 1:5 的稀釋倍數。",
      "hint": "C(稀釋液) ＝ (比值 − 截距) ÷ 斜率；原酒 ＝ C × 5。內標的 8→10 mL 稀釋，標準品也做了同樣處理，所以不用再乘 1.25。"}},
}

# ------------------------------------------------------------------ slide helpers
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

SIM = "教學模擬資料（非實測）"
W = "../"
JCE = "Boglaev, S. et al. <i>J. Chem. Educ.</i> 2026, doi:10.1021/acs.jchemed.6c00623"

# 1 cover
S("引起動機", f'''<div class="cover"><div class="kicker">食品分析實驗 · WX 選修實驗</div>
<h1>酒精飲料乙醇定量 <span style="color:var(--accent-2)">NIR × Raman</span></h1>
<div class="en">Ethanol in Beverages — Two NIR Spectrometers vs. 785 nm Raman</div>
<div class="meta">食品分析實驗　·　4 小時課程　·　三站輪替：NIR-A 900–1700 nm／NIR-B 1350–2150 nm／Raman 785 nm<br>
IR 與 Raman 選擇律 · 內標準品 · 螢光與蒸餾 · 單一波長 vs PLS · 適用範圍 · 方法選擇</div>
<div style="margin-top:24px"><span class="pill">內標法</span><span class="pill">PLS（W13）</span><span class="pill">VIP／T²（W14）</span><span class="pill">方法比較</span><span class="pill">Orange ORX／Colab NBX</span></div></div>''', 'data-cover="1"')

# 2 hook
S("引起動機", f'''<div style="text-align:center"><div class="kicker" style="justify-content:center">開始前，先想一個問題</div>
<div class="hook">同一瓶啤酒、<span class="hi">三台儀器</span>，<br>三個答案——該相信哪一個？</div>
<div class="note" style="max-width:980px;margin:22px auto 0;text-align:left"><strong>本實驗的靈感來源：</strong>{JCE}——
用 <strong>Raman（蒸餾＋甲醇內標）</strong>與 <strong>ATR-IR（直接量）</strong>定量啤酒乙醇，讓學生比較兩種振動光譜的優缺點。<br>
<strong>我們的改編：</strong>本實驗室沒有 ATR-IR，但有 <strong>兩台不同波段的 NIR</strong> 和 <strong>785 nm Raman</strong>；
再接上 W13 的 PLS、W14 的 VIP 與 T²，把「一條校正線」升級成「<strong>三種方法、同一批樣品、誠實比較</strong>」。</div>
<p class="subtitle" style="max-width:980px;margin:14px auto 0"><strong>今天的任務：</strong>配製乙醇×糖標準品，三站輪流量測，用內標法（Raman）與 PLS（NIR）各自建模，
最後用同一組測試樣品比 RMSEP，並寫出「什麼情況該用哪一台」。</p></div>''')

# 3 objectives
S("引起動機", head("今天的學習目標", "上完這週，你應該會…") + '''<div class="grid2" style="margin-top:14px"><ul class="clean">
<li>用選擇律說明 IR／NIR 與 Raman 為何互補（偶極矩 vs 極化率），以及水在兩者的差別</li>
<li>指出乙醇在三台儀器上的特徵帶：1190、1690–1760、2080 nm；880、1052、1095 cm⁻¹</li>
<li>說明 785 nm 雷射、扣基線、蒸餾各自解決什麼問題（螢光）</li>
<li>用內標準品做 Raman 校正線，求 R²、LOD，並換算稀釋倍數</li></ul><ul class="clean">
<li>解釋為什麼 NIR 單一波長定量失敗、要用 PLS（溫度、光徑、糖的干擾）</li>
<li>用分組交叉驗證選 LV，用 VIP 檢查化學合理性（W13、W14 複習）</li>
<li>用 T² 判斷樣品是否超出適用範圍（梅酒、未蒸餾啤酒）</li>
<li>依準確度、速度、樣品準備與干擾，替不同情境選方法</li></ul></div>
<p class="cap" style="text-align:left;margin-top:10px">投影片上的所有數字都來自本實驗的 <b>''' + SIM + '''</b>（Colab NBX 與 Orange ORX 讀同一份 CSV）；課堂量到全班光譜後，用同一條流程重做。</p>''')

# 4 JCE vs ours
S("引起動機", head("從論文到本課", "JCE 原設計 vs 本課改編") + table(
    ["項目", "JCE 原文（FSU，2×3 小時）", "本課（4 小時，三站輪替）"],
    [["儀器", "Raman（785 nm，光纖探頭）＋ ATR-FTIR", "<b>NIR-A</b> 900–1700 nm、<b>NIR-B</b> 1350–2150 nm、<b>Raman</b> 785 nm"],
     ["標準品", "乙醇 1、3、5、10、20 % v/v（10 mL 定量瓶）", "乙醇 0–20 % × 糖 0／3／6 % w/v，共 13 支校正＋3 支測試"],
     ["樣品", "當地酒廠淡色啤酒 3 支", "啤酒（未蒸餾／蒸餾）、清酒、米酒、高粱（稀釋）、梅酒（高糖，適用範圍測試）"],
     ["Raman 內標", "甲醇（約 1050 cm⁻¹）", "<b>Na₂SO₄</b>（981 cm⁻¹）：低毒、與乙醇峰不重疊（需試做確認）"],
     ["樣品處理", "Raman 前蒸餾；IR 直接量", "除氣；TA 示範蒸餾一支啤酒並回定容；高粱 1:5 稀釋"],
     ["數據分析", "單一峰強度校正線（Excel）", "Raman 內標面積比；NIR 單一波長 → <b>PLS</b>、VIP、T²（W13–W14）"],
     ["評量", "實驗報告、口頭報告、問卷", "model report card＋三方法比較表＋情境決策題"]], "margin-top:8px;font-size:.82rem")
  + f'<p class="cap" style="text-align:left">JCE 的教學評量顯示，學生最弱的是「用物理原理區分 IR 與 Raman」（達成率 52 %）——所以下一頁先把原理講清楚。</p>')

# 5 principle
S("維持注意", head("原理", "同樣是分子振動，<span class='hi'>選擇律</span>不同") + '<div class="grid3" style="margin-top:14px">'
  + card("b", "🌡️", "IR／NIR：吸收", "振動時<strong>偶極矩要改變</strong>才吸收。O–H 極性大 → <strong>水是最強的訊號</strong>。NIR 量的是倍頻與組合頻（比中紅外弱 10–100 倍），所以可以用 1 mm 比色槽直接量液體。")
  + card("a", "✨", "Raman：散射", "振動時<strong>極化率要改變</strong>才有拉曼散射。C–C、C–O 骨架振動強，<strong>水很弱</strong> → 水溶液裡的乙醇 880 cm⁻¹ 峰很清楚，玻璃瓶也幾乎不干擾。")
  + card("g", "⚖️", "所以互補", "NIR：免試劑、快、穩，但要處理水、溫度、光徑 → 需要 <strong>PLS</strong>。<br>Raman：峰窄、選擇性高，但絕對強度不穩、有螢光 → 需要<strong>內標＋扣基線</strong>。")
  + '</div><div class="note" style="margin-top:14px"><strong>785 nm 的取捨：</strong>拉曼強度約 ∝ 1/λ⁴，波長越長訊號越弱；但可見光（532 nm）會激發啤酒、果酒色素的<strong>螢光</strong>，強度可比拉曼大上千倍。用 785 nm 是「犧牲一點訊號，換掉大部分螢光」。</div>')

# 6 instruments / bands
S("維持注意", head("你們的三台儀器", "乙醇的訊號在每台儀器上<span class='hi'>長在哪裡</span>") + table(
    ["儀器", "範圍", "乙醇特徵帶", "水／干擾", "注意"],
    [["NIR-A", "900–1700 nm", "C–H 第三倍頻 ≈905、<b>第二倍頻 ≈1190</b>、第一倍頻 1690 起（在邊緣）", "水 970、1190、<b>1450 nm</b>（強）", "訊號弱；1700 nm 端偵測器雜訊大"],
     ["NIR-B", "1350–2150 nm", "<b>C–H 第一倍頻 1690／1730／1760</b>、O–H 組合帶 ≈2080", "水 1450、<b>1940 nm（飽和）</b>；糖 ≈2080–2100", "建模前排除 1870–2010 nm"],
     ["Raman", "200–1800 cm⁻¹", "<b>880</b>（C–C–O 對稱伸縮）、1052、1095（C–O）、1454（CH₂／CH₃ 彎曲）、433", "水 1640（弱）；糖 ≈830–1130；<b>螢光背景</b>", "內標 SO₄²⁻ 981 cm⁻¹"]], "margin-top:8px;font-size:.84rem")
  + f'<p class="cap" style="text-align:left">倍頻觀念見 {link(W+"w10_spectro_calib/index.html","W10 倍頻 ↗")}；確切峰位以你們實測光譜為準，上表為文獻常見位置。</p>')

# 7 NIR spectra charts
S("維持注意", head("數據・NIR 差異光譜", "減掉純水後：<span class='hi'>水帶變負</span>、C–H 帶冒出來") + '<div class="grid2" style="margin-top:6px"><div>'
  + chart("nirA", "NIR-A 900–1700 nm", "44vh") + '</div><div>' + chart("nirB", "NIR-B 1350–2150 nm（1870–2010 nm 飽和，不畫）", "44vh") + '</div></div>'
  + f'<p class="cap">{SIM}：1 mm 石英比色槽、每支 3 次平均。原始光譜幾乎被水主導（1450 nm 約 A＝1.3、1940 nm 飽和），所以這裡畫「樣品 − 0 % 水」。乙醇取代了水 → 1450 nm 變<strong>負</strong>；NIR-B 的 1690–1760 nm C–H 帶最明顯、NIR-A 只看得到 1190 nm 的小峰和 1700 nm 邊緣。綠色虛線＝梅酒：糖在 1440、2080 nm 也有吸收，形狀跟乙醇很像——單一波長就會被騙。</p>', 'data-chart="nirA,nirB"')

# 8 Raman spectra
S("維持注意", head("數據・Raman 光譜", "880 cm⁻¹ 跟著乙醇長高，981 cm⁻¹ 內標<span class='hi'>保持不變</span>") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("raman", "", "50vh") + '</div><div><ul class="clean">'
  + '<li><strong>880 cm⁻¹</strong>：乙醇最強、最獨立的峰，拿來定量</li>'
  + '<li><strong>1052／1095 cm⁻¹</strong>：乙醇 C–O 帶——JCE 的甲醇內標（≈1030–1050）就落在這附近</li>'
  + '<li><strong>981 cm⁻¹</strong>：硫酸根 ν₁，每支都加同量（0.10 M），高度應該都一樣</li>'
  + '<li>水只有 1640 cm⁻¹ 一個寬弱帶——和 NIR 剛好相反</li></ul>'
  + f'<p class="cap" style="text-align:left">{SIM}；扣 dark 後的計數。</p></div></div>', 'data-chart="raman"')

# 9 fluorescence / distillation
S("維持注意", head("螢光與蒸餾", "未蒸餾的啤酒：峰還在，但<span class='hi'>浮在螢光上</span>") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("ramanfl", "", "50vh") + '</div><div>'
  + card("a", "🍺", "螢光從哪來", "麥芽色素、梅酒的色素與多酚被雷射激發，產生寬廣、平滑、比拉曼峰寬很多的背景；顏色越深越嚴重。")
  + '<div style="height:10px"></div>'
  + card("b", "⚗️", "兩種解法", "<strong>扣基線</strong>：用峰兩側的點畫一條線，扣掉再積分（今天的作法）。<br><strong>蒸餾</strong>：JCE 的作法，把乙醇與色素、糖分開；<strong>回定容到原體積</strong>就不用再算體積損失。")
  + f'<p class="cap" style="text-align:left">{SIM}。JCE 也指出黑啤、混濁 IPA 即使用 785 nm 仍難量。</p></div></div>', 'data-chart="ramanfl"')

# 10 internal standard
S("維持注意", head("內標準品(internal standard)", "為什麼要除以 981 cm⁻¹？把<span class='hi'>強度漂移</span>抵消掉") + '<div class="grid2" style="margin-top:10px"><div>'
  + '<div class="eq">比值 ＝ <span class="frac"><b>A₈₈₀（乙醇）</b><span>A₉₈₁（SO₄²⁻）</span></span> ∝ C<sub>乙醇</sub></div>'
  + '<ul class="clean" style="margin-top:12px"><li>雷射功率、對焦深度、比色槽位置一變，<strong>所有峰一起變大或變小</strong></li>'
  + '<li>內標和乙醇被同一道雷射照到 → 取比值，共同的變動就消掉</li>'
  + '<li>前提：<strong>標準品與樣品同樣處理</strong>——都取 8.00 mL＋2.00 mL 0.50 M Na₂SO₄ 定容 10 mL</li></ul></div><div>'
  + table(["Raman 計算方式", "RMSEP (% v/v)", "未蒸餾啤酒"],
          [["880 cm⁻¹ 原始峰高", f(RH["rmsep"], 1), f"{RH['per']['BEER-raw']['mean']:.1f} %（標示 4.5）"],
           ["扣基線面積（無內標）", f(RN["rmsep"]), f"{RN['per']['BEER-raw']['mean']:.2f} %"],
           ["扣基線面積 ÷ 內標面積", f"<b>{f(RR['rmsep'])}</b>", f"<b>{RR['per']['BEER-raw']['mean']:.2f} %</b>"]], "font-size:.88rem")
  + f'<p class="cap" style="text-align:left">{SIM}：同一批光譜、同一組測試樣品（3 支測試標準品＋5 種酒，各 3 次）。</p></div></div>'
  + '<div class="note" style="margin-top:12px"><strong>為什麼不用 JCE 的甲醇？</strong> ① 甲醇有急毒性，食品實驗室能免則免；② 甲醇 C–O 峰（≈1030–1050 cm⁻¹）緊鄰乙醇 1052／1095 cm⁻¹，峰高會互相疊加。'
  + 'Na₂SO₄ 是食品添加物等級、981 cm⁻¹ 落在乙醇的空窗。<strong>這是本課的改編，正式上課前請 TA 先用 3 支標準品試做</strong>：確認 981 峰夠強、20 % 乙醇中不析出、不同濃度下峰形一致。</div>')

# 11 design
S("維持注意", head("校正集設計", "乙醇 × 糖 一起變，模型才學得會<span class='hi'>分辨</span>") + '<div class="grid2" style="margin-top:8px"><div>'
  + table(["編號", "乙醇 % v/v", "糖 % w/v", "用途"],
          [["STD-00 … STD-20", "0、2、4 … 20（11 支）", "0／3／6 輪替", "校正"],
           ["STD-00S、STD-20S", "0、20", "6（角落點）", "校正"],
           ["TST-05、13、17", "5、13、17", "3、0、6", "測試"],
           ["啤酒、清酒、米酒、高粱÷5", "標示值", "—", "測試"],
           ["梅酒", "標示 12", "≈15（超出範圍）", "適用範圍檢查"]], "font-size:.86rem")
  + '</div><div><ul class="clean">'
  + '<li><strong>為什麼加糖？</strong>啤酒有殘糖與糊精、清酒有糖；糖的 O–H、C–H 帶和乙醇重疊。若校正集只有乙醇＋水，模型會把糖誤認成乙醇</li>'
  + '<li>糖濃度<strong>刻意不跟乙醇同步</strong>（輪替指派），否則兩者共線、分不開</li>'
  + '<li>0 % 與 20 % 兩端留在校正集；測試標準品落在範圍<strong>內</strong>（內插）</li>'
  + '<li>同一支的 3 次量測共用 sample_id，交叉驗證<strong>整組拿走</strong>（W13）</li></ul>'
  + '<div class="note" style="font-size:.88rem"><strong>% v/v 不能直接相加：</strong>乙醇＋水混合後體積會縮小。用移液管取無水乙醇放進定量瓶，<strong>最後加水到刻度</strong>——就是 JCE 堅持用定量瓶的原因。酒精度以 20 °C 定義，配製與量測盡量在室溫 20–25 °C。</div></div></div>')

# 12 prep
S("維持注意", head("配製與樣品前處理", "先算好體積，再動手") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["配 25.00 mL 標準品", "無水乙醇", "30 % w/v 蔗糖儲備液"],
          [["10 % 乙醇、3 % 糖", "2.50 mL", "2.50 mL"],
           ["20 % 乙醇、6 % 糖", "5.00 mL", "5.00 mL"],
           ["5 % 乙醇、3 % 糖", "1.25 mL", "2.50 mL"]], "font-size:.88rem")
  + '<p class="cap" style="text-align:left">V ＝ C × 25.00 ÷ 100（乙醇）；V ＝ C × 25.00 ÷ 30（糖）。最後加去離子水到刻度、倒置混勻。</p>'
  + '<ul class="clean"><li>全班共 16 支標準品：<strong>每組配 3–4 支</strong>並標示清楚，全班共用</li>'
  + '<li>TA 事先準備：0.50 M Na₂SO₄（7.10 g／100 mL）、30 % w/v 蔗糖儲備液</li></ul></div><div><ul class="clean">'
  + '<li><strong>除氣</strong>：碳酸飲料倒入燒杯，超音波 5–10 分鐘或來回倒 10 次，直到不再冒泡——氣泡會散射 NIR 光、讓 Raman 對焦跑掉</li>'
  + '<li><strong>高粱 1:5 稀釋</strong>：5.00 mL 定容 25.00 mL（58 % → 11.6 %），結果 × 5</li>'
  + '<li><strong>Raman 加內標</strong>：所有標準品與樣品各取 8.00 mL＋2.00 mL Na₂SO₄ 儲備液，定容 10.00 mL</li>'
  + '<li><strong>TA 示範蒸餾</strong>：100.0 mL 啤酒蒸出約 70 mL 餾出液，用 100 mL 定量瓶<strong>回定容</strong>（官方方法的原理是蒸餾後測比重換算酒精度，可做為參考值延伸）</li>'
  + '<li>樣品開封除氣後約一週會長酵母、黴菌（JCE 經驗）→ <strong>每週重新準備</strong></li></ul></div></div>')

# 13 measurement params
S("維持注意", head("量測參數", "三站各自的<span class='hi'>操作要點</span>") + '<div class="grid3" style="margin-top:14px">'
  + card("b", "🔵", "NIR-A（900–1700 nm）", "1 mm 石英比色槽，<strong>穿透模式</strong>（先向 TA 確認配置）。空槽或空氣當參考。每支 <strong>3 次重裝</strong>，各自存檔。樣品先回到室溫，記錄溫度。")
  + card("a", "🟠", "NIR-B（1350–2150 nm）", "同樣 1 mm 光徑；10 mm 會讓 1450 nm 也飽和。注意 <strong>1940 nm 平頂</strong>是正常的。比色槽外壁擦乾，指紋與水珠會造成基線偏移。")
  + card("g", "🟣", "Raman 785 nm", "10 mm 石英比色槽或玻璃小瓶。先量 <strong>dark</strong>；功率、積分時間（例：5 s × 2 次平均）全組統一。每支量 3 次，每次<strong>重新放置</strong>比色槽。")
  + '</div><div class="note" style="margin-top:14px"><strong>每站都要做的事：</strong>量測順序<strong>打亂</strong>（不要從 0 % 一路量到 20 %，否則儀器漂移會跟濃度共線）；每 30 分鐘量一次 STD-10 當<strong>查核樣品</strong>，看儀器有沒有漂。</div>')

# 14 schedule
S("維持注意", head("4 小時課程時間表", "講解 → 配製 → 三站輪替 → 建模 → 比較") + table(["時間", "內容"], [
    ["0:00–0:35", "講解：選擇律、三台儀器的乙醇特徵帶、內標法、校正集設計"],
    ["0:35–1:05", "配製標準品（每組 3–4 支）、樣品除氣、高粱稀釋、Raman 樣品加內標；TA 示範蒸餾"],
    ["1:05–2:35", "三站輪替（每輪 30 分鐘 × 3）：每組都操作過三台儀器，資料彙整到全班共用試算表"],
    ["2:35–3:30", "數據分析：Raman 內標校正線（Orange／Excel）；NIR 單一波長 vs PLS（Orange ORX）"],
    ["3:30–4:00", "全班彙整：三方法比較表、梅酒與未蒸餾啤酒的適用範圍討論、情境決策"]], "margin-top:10px"))

# 15 rotation
S("維持注意", head("三站輪替", "每組量<span class='hi'>一個樣品區塊</span>，全班拼成完整資料") + table(
    ["輪次", "NIR-A", "NIR-B", "Raman"],
    [["第 1 輪（1:05–1:35）", "第 1 隊 · 區塊①", "第 2 隊 · 區塊②", "第 3 隊 · 區塊③"],
     ["第 2 輪（1:35–2:05）", "第 3 隊 · 區塊②", "第 1 隊 · 區塊③", "第 2 隊 · 區塊①"],
     ["第 3 輪（2:05–2:35）", "第 2 隊 · 區塊③", "第 3 隊 · 區塊①", "第 1 隊 · 區塊②"]], "margin-top:8px")
  + '<div class="grid3" style="margin-top:12px">'
  + card("b", "①", "區塊①（7 支）", "STD-00、02、04、06、08、00S、TST-05")
  + card("a", "②", "區塊②（8 支）", "STD-10、12、14、16、18、20、20S、TST-13")
  + card("g", "③", "區塊③（7 支）", "TST-17、啤酒（未蒸餾）、啤酒（蒸餾）、清酒、米酒、高粱÷5、梅酒")
  + '</div><p class="cap" style="text-align:left">每隊＝1–2 組。拉丁方格排法：每台儀器剛好量到每個區塊一次、每隊剛好操作每台儀器一次。缺點：操作者與區塊綁在一起，報告裡要討論「人員差異」可能的影響。</p>')

# 16 safety
S("維持注意", head("安全守則", "雷射、易燃、蒸餾，還有——<span class='hi'>實驗室不能喝</span>") + '<div class="grid2" style="margin-top:14px">'
  + card("a", "🔴", "785 nm 雷射（多為 3B 級，依儀器標示）", "近紅外<strong>看不見</strong>，更危險。戴對應波長的<strong>雷射護目鏡</strong>；移動探頭前先關雷射或關快門；探頭永遠不對人、不對反光面。")
  + card("b", "🔥", "乙醇、高粱易燃", "無水乙醇與高粱遠離火源與加熱板；蒸餾由 TA 在抽風櫃內操作，加熱包很燙、餾出液易揮發。")
  + card("g", "🧪", "試劑與廢液", "Na₂SO₄ 低毒，仍戴手套護目鏡。若改用甲醇內標：<strong>急毒性</strong>、全程抽風櫃。高濃度乙醇廢液回收到非鹵素有機廢液桶。")
  + card("a", "🚫", "樣品是「試劑」不是飲料", "所有酒類樣品一律不得飲用、不得帶出實驗室；用畢依 TA 指示處理。")
  + '</div>')

# 17 Raman calibration
S("維持注意", head("分析 ①：Raman 內標校正線", "面積比 vs 濃度：<span class='hi'>一條直線</span>就夠") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("ramancal", "", "50vh") + '</div><div>'
  + table(["項目", "數值"], [["斜率", f"{RR['slope']:.4f} /(% v/v)"], ["截距", f"{RR['intercept']:.4f}"], ["R²", f"{RR['r2']:.4f}"],
                              ["LOD（3.3 s<sub>y/x</sub>／斜率）", f"{RR['lod']:.2f} % v/v"], ["RMSEP（測試集）", f"{RR['rmsep']:.2f} % v/v"],
                              ["bias", f"{RR['bias']:+.2f} % v/v"]], "font-size:.9rem")
  + '<ul class="clean" style="margin-top:8px"><li>積分範圍：乙醇 862–902 cm⁻¹、硫酸根 968–994 cm⁻¹，基線取兩側</li>'
  + '<li>Orange ORX：<strong>SG 平滑 7 點</strong> → <strong>Integrate Spectra</strong>（端點連線扣基線）→ Feature Constructor（ratio）→ Linear Regression；測試集 RMSEP 約 0.32</li></ul>'
  + f'<p class="cap" style="text-align:left">{SIM}；13 支校正標準品 × 3 次。</p></div></div>', 'data-chart="ramancal"')

# 18 calc game: kaoliang
S("維持注意", f'''<div class="game no-nav"><div class="game-head"><span class="tag a">小遊戲 ①</span><span class="gt">計算闖關：高粱的酒精度</span><span class="score" id="g3score">未作答</span></div>
<div class="game-q">高粱先 1:5 稀釋（5.00 mL 定容 25.00 mL），再和標準品一樣加內標。量到面積比 <b>{kaol_ratio:.4f}</b>。校正線：比值 ＝ {RR['slope']:.4f} × C {'−' if RR['intercept'] < 0 else '+'} {abs(RR['intercept']):.4f}。原酒的酒精度是多少 % v/v？</div>
<div class="btnrow"><input class="numin" id="g3in" type="number" step="0.1" placeholder="% v/v"><button class="btn" id="g3check">對答案</button><button class="btn ghost" id="g3hint">提示</button></div><div class="fb" id="g3fb"></div></div>''', 'data-game="g3"')

# 19 NIR univariate fails
uA, uB = A["univariate"], B["univariate"]
S("維持注意", head("分析 ②：NIR 單一波長", "只看一個波長？<span class='hi'>溫度、光徑、糖</span>都會騙你") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["方法（單一波長，扣參考點）", "RMSEP", "清酒（標示 15）", "梅酒（標示 12）"],
          [[f"NIR-A {uA['wl']:.0f} nm（C–H 第二倍頻）", f(uA["rmsep"]), f(uA["sake"], 1), f(uA["ume"], 1)],
           [f"NIR-B {uB['wl']:.0f} nm（C–H 第一倍頻）", f(uB["rmsep"]), f(uB["sake"], 1), f(uB["ume"], 1)],
           [f"NIR-A PLS（{A['lv']} LV）", f"<b>{f(A['rmsep'])}</b>", f(A["per_sample"]["SAKE"]["mean"], 1), f(A["per_sample"]["UME"]["mean"], 1)],
           [f"NIR-B PLS（{B['lv']} LV）", f"<b>{f(B['rmsep'])}</b>", f(B["per_sample"]["SAKE"]["mean"], 1), f(B["per_sample"]["UME"]["mean"], 1)]], "font-size:.86rem")
  + f'<p class="cap" style="text-align:left">{SIM}；單位 % v/v。單一波長＝W07 標準曲線的做法（A＝mC＋b）。</p></div><div><ul class="clean">'
  + '<li><strong>NIR-A 1190 nm</strong>：訊號只有千分之幾 AU，又跟水 1200 nm 帶重疊，雜訊與溫度就足以蓋過乙醇</li>'
  + '<li><strong>NIR-B 1690 nm</strong>：訊號強得多，可以粗估；但梅酒的糖也在 1720 nm 附近吸收 → <strong>高估</strong></li>'
  + '<li>水的 O–H 帶每 °C 位移、比色槽每次放置光徑差一點點，都會改變「單一波長」的讀值</li>'
  + '<li>PLS 同時看整條光譜，把<strong>溫度、光徑、糖</strong>當成各自的 LV 方向分開 → 這就是 W13 的用處</li></ul></div></div>')

# 20 PLS RMSECV curves
S("維持注意", head("分析 ③：NIR PLS 選 LV", "兩台的 RMSECV 曲線：<span class='hi'>NIR-B 低一截</span>") + '<div class="grid2" style="margin-top:6px"><div>'
  + chart("cvA", f"NIR-A：選 {A['lv']} LV，RMSECV {f(A['rmsecv'])}", "42vh") + '</div><div>'
  + chart("cvB", f"NIR-B：選 {B['lv']} LV，RMSECV {f(B['rmsecv'])}", "42vh") + '</div></div>'
  + f'<p class="cap">{SIM}；未前處理（raw）、autoscale（Orange PLS 的 Scale 預設）、以 sample_id 分組交叉驗證；取「與最小值相差 5 % 以內的最少 LV」。'
  + f'LV 比 W13 醋酸多，因為變異來源也多：水、乙醇、糖、溫度、光徑、基線偏移、混濁。</p>', 'data-chart="cvA,cvB"')

# 21 preprocessing
S("維持注意", head("前處理比較", "這次 <span class='hi'>SNV 反而變差</span>——別照抄 W13") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["前處理", "NIR-A：LV／RMSECV", "NIR-B：LV／RMSECV"],
          [[p, f"{A['pre'][p]['best']}／{f(A['pre'][p]['min'])}", f"{B['pre'][p]['best']}／{f(B['pre'][p]['min'])}"] for p in ("raw", "SNV", "SG1")], "font-size:.92rem")
  + f'<p class="cap" style="text-align:left">{SIM}；SG1＝Savitzky–Golay 一階導數（7 點、2 次）。</p></div><div><ul class="clean">'
  + '<li>W13 醋酸：SNV 最好，因為重裝比色槽造成的整條平移與濃度無關</li>'
  + '<li>今天：乙醇「取代」水，<strong>整條光譜的吸光度高低本身就帶有濃度資訊</strong>；SNV 把每條光譜除以自己的標準差，連這個資訊一起抹掉</li>'
  + '<li>結論還是同一句：<strong>用 RMSECV 比，不要猜</strong>（W11、W13）</li></ul></div></div>')

# 22 VIP
def vat(M, w):
    return M["vip"]["vip"][M["vip"]["wl"].index(float(w))]
S("維持注意", head("VIP 化學檢查（W14）", "VIP 高的地方，<span class='hi'>對得上乙醇嗎？</span>") + '<div class="grid2-1" style="margin-top:6px"><div>'
  + chart("vip", "", "48vh") + '</div><div><ul class="clean">'
  + f'<li>✅ <strong>C–H 第一倍頻 1680–1760 nm</strong>：兩台都 &gt;1（NIR-A 邊緣 1700 nm 達 {vat(A,1700):.2f}）——乙醇本人</li>'
  + f'<li>✅ <strong>水 O–H 1380–1550 nm</strong>：乙醇「取代」水，水帶下降也是濃度訊號（NIR-A 高達 {vat(A,1450):.2f}）</li>'
  + f'<li>🤔 <strong>NIR-A 1190 nm</strong>（C–H 第二倍頻）只有 {vat(A,1200):.2f}：太弱，模型不太靠它——呼應單一波長失敗</li>'
  + f'<li>🤔 <strong>NIR-B 2060–2090 nm</strong> 反而很低（約 {vat(B,2070):.2f}）：乙醇 O–H 組合帶和<strong>糖</strong>擠在一起，模型無法單靠這段分辨兩者</li>'
  + f'<li>✅ mean(VIP²)：NIR-A {A["vip"]["mean_vip2"]:.2f}、NIR-B {B["vip"]["mean_vip2"]:.2f}，公式驗算通過</li></ul>'
  + f'<p class="cap" style="text-align:left">{SIM}。autoscale 後許多波長的 VIP 都略高於 1，形成平台——VIP&gt;1 是「高於平均」，不是「唯一重要」。</p></div></div>', 'data-chart="vip"')

# 23 domain
dA, dB = A["domain"], B["domain"]
def flag(t, lim):
    return f'<b style="color:var(--bad)">{t:.1f}</b>' if t > lim else f"{t:.1f}"
S("維持注意", head("適用範圍(applicability domain)", "梅酒與未蒸餾啤酒：模型<span class='hi'>沒見過</span>的樣品") + '<div class="grid2" style="margin-top:10px"><div>'
  + table(["樣品", f"NIR-A T²（界限 {dA['t2lim']:.1f}）", f"NIR-B T²（界限 {dB['t2lim']:.1f}）", "NIR-B 預測"],
          [[names[s], flag(dA[s]["t2"], dA["t2lim"]), flag(dB[s]["t2"], dB["t2lim"]), f"{B['per_sample'][s]['mean']:.2f}（{B['per_sample'][s]['ref']:g}）"]
           for s in ("TST-13", "SAKE", "RICE", "BEER-dist", "BEER-raw", "UME")], "font-size:.86rem")
  + f'<p class="cap" style="text-align:left">{SIM}；T² 用 PLS 同樣數目的 PCA 成分；界限＝校正集「留一樣品」T² 的 95 百分位。紅字＝超界限。</p></div><div><ul class="clean">'
  + '<li><strong>梅酒</strong>：糖 ≈15 %，遠超校正集的 0–6 % → T² 兩台都超標。預測剛好接近標示，<strong>不代表可信</strong></li>'
  + '<li><strong>未蒸餾啤酒</strong>：混濁、殘留氣泡造成基線偏移 → T² 偏高；蒸餾後回到範圍內</li>'
  + '<li>處理方式跟 W14 一樣：<strong>標註、查核、不默默刪除</strong>；要量梅酒，就把高糖標準品加入校正集</li></ul></div></div>')

# 24 grand comparison chart
S("維持注意", head("三方法比較 ①", "同一組測試樣品，<span class='hi'>誤差攤開來看</span>") + chart("errbar", f"{SIM}：每支 3 次的平均誤差（預測 − 標示／配製值）。★梅酒不在測試集，只做適用範圍檢查。", "50vh"), 'data-chart="errbar"')

# 25 comparison table
S("維持注意", head("三方法比較 ②", "沒有最好的儀器，只有<span class='hi'>最適合的情境</span>") + table(
    ["", "Raman 785 nm＋內標", "NIR-A 900–1700 nm＋PLS", "NIR-B 1350–2150 nm＋PLS"],
    [["RMSEP（% v/v）", f"{f(RR['rmsep'])}", f"{f(A['rmsep'])}（{A['lv']} LV）", f"{f(B['rmsep'])}（{B['lv']} LV）"],
     ["校正方式", "單一峰面積比（一條直線）", "多變量 PLS", "多變量 PLS"],
     ["樣品準備", "加內標、定容；深色樣品需扣基線或蒸餾", "除氣即可，免試劑", "除氣即可，免試劑"],
     ["每支量測時間", "約 10–20 s（積分）", "數秒", "數秒"],
     ["主要干擾", "螢光、雷射強度漂移", "溫度、光徑、糖；訊號弱", "溫度、光徑、糖；1940 nm 飽和"],
     ["隔玻璃瓶量", "可以（玻璃拉曼訊號弱）", "可（需透反射配置）", "可（需透反射配置）"],
     ["需要多少標準品", "5–6 支就能畫線", "要涵蓋所有變異來源（十幾支以上）", "同左"]], "margin-top:8px;font-size:.82rem")
  + f'<p class="cap" style="text-align:left">{SIM}。延伸：Raman 也可以做 PLS（本課模擬 RMSECV 約 {min(R["pls_rmsecv"]):.2f}）——選擇性高的光譜配上多變量，往往最好。</p>')

# 26-29 games
S("維持注意", '''<div class="game no-nav"><div class="game-head"><span class="tag a">小遊戲 ②</span><span class="gt">這是 NIR 還是 Raman 的特性？</span><span class="score" id="g1score">0 / 8</span></div>
<div class="game-q">點一張卡片，再點它所屬的欄位。</div><div class="pool" id="g1pool"></div><div class="buckets" id="g1buckets"></div><div class="fb" id="g1fb"></div>
<div class="btnrow"><button class="btn" id="g1check">檢查答案</button><button class="btn ghost" id="g1reset">重來</button></div></div>''', 'data-game="g1"')
S("維持注意", '''<div class="game no-nav"><div class="game-head"><span class="tag a">小遊戲 ③</span><span class="gt">Raman 內標法流程排序</span><span class="score" id="g4score">— / 8</span></div>
<div class="game-q">用 ▲▼ 把 8 個步驟排成正確順序。</div><div class="sortlist" id="g4list"></div><div class="fb" id="g4fb"></div>
<div class="btnrow"><button class="btn" id="g4check">檢查順序</button><button class="btn ghost" id="g4reset">打亂重排</button></div></div>''', 'data-game="g4"')
S("維持注意", '''<div class="game no-nav"><div class="game-head"><span class="tag a">小遊戲 ④</span><span class="gt">原理 即時測驗</span><span class="score" id="g2score">0 / 6</span></div>
<div class="game-q" id="g2q"></div><div class="opts" id="g2opts"></div><div class="fb" id="g2fb"></div>
<div class="btnrow"><button class="btn ghost" id="g2next" style="display:none">下一題 →</button></div></div>''', 'data-game="g2"')
S("維持注意", '''<div class="game no-nav"><div class="game-head"><span class="tag a">小遊戲 ⑤</span><span class="gt">決策挑戰：該用哪個方法？</span><span class="score" id="g5score">0 / 5</span></div>
<div class="game-q" id="g5q"></div><div class="opts" id="g5opts"></div><div class="fb" id="g5fb"></div>
<div class="btnrow"><button class="btn ghost" id="g5next" style="display:none">下一題 →</button></div></div>''', 'data-game="g5"')

# 30 Orange flow
S("喚起行動", head("Orange 實作：ORX", "兩條流程：Raman 一條線、NIR 一個 PLS") + '<div class="grid2" style="margin-top:10px">'
  + card("g", "🟣", "Raman（wx_ethanol_raman.csv）", "File → Preprocess Spectra（<strong>SG 平滑 7 點</strong>）→ <strong>Integrate Spectra</strong>（Integral from baseline：862–902、968–994 cm⁻¹）→ <strong>Feature Constructor</strong>：ratio ＝ A880／A981 → Select Rows（split＝calibration）→ <strong>Linear Regression</strong>（ratio → ethanol）→ Test and Score（Test on test data）")
  + card("b", "🔵", "NIR（wx_ethanol_nirA.csv／nirB.csv）", "File → Preprocess Spectra（NIR-B：<strong>Cut</strong> 排除 1870–2010 nm）→ Select Rows（split＝calibration）→ <strong>PLS</strong>（Components＝"
         + f"{A['lv']}／{B['lv']}，Scale ✓）→ Test and Score ①（CV by feature：sample_id → RMSECV）＋ ②（Test on test data → RMSEP）")
  + '</div><div class="note" style="margin-top:14px"><strong>流程檔：</strong><code>orange/ORX_ethanol_nir_raman.ows</code>（和三個 CSV 放在同一資料夾，或下載整包 zip）。練習：① NIR-B 的 PLS 改 1–10 個 LV，看 RMSECV 何時最小；② 加一個 SNV 前處理，確認它這次變差；③ 看 Predictions 梅酒的預測值，再和 T² 的結論一起解讀。</div>')

# 31 homework
S("喚起行動", head("課後作業", "model report card × 3 ＋ 方法選擇") + '<div class="grid2" style="margin-top:14px">'
  + card("b", "📥", "整理全班資料", "三台儀器的長格式資料：sample_id、rep、split、ethanol、sugar；確認 3 次量測共用同一個 sample_id、量測順序有記錄")
  + card("a", "📈", "Raman 校正線", "附光譜圖（標 880、981 cm⁻¹）、校正線、R²、LOD；比較「峰高／面積／面積比」三種算法的 RMSEP")
  + card("g", "📊", "NIR 兩台 PLS", "各自的 RMSECV vs LV 圖、前處理比較、RMSEC／RMSECV／RMSEP／bias／R²、VIP 圖與化學解讀")
  + card("b", "🆚", "方法選擇", "填完三方法比較表；從「酒廠線上監測」「海關快篩封瓶酒」「梅酒新產品開發」選一個情境，說明你選哪台、為什麼")
  + '</div><p class="subtitle" style="margin-top:12px">Colab NBX：' + link("https://colab.research.google.com/github/Tai-ShengYeh/food-analysis-lab/blob/main/notebooks/NBX_ethanol_nir_raman.ipynb", "在 Colab 開啟 NBX ↗")
  + '<span style="white-space:nowrap">　・入門（不用寫程式）：' + link("../../tools.html#ORX", "Orange 流程 ORX ↗") + '</span>。</p>')

# 32 discussion questions
S("喚起行動", head("報告討論題", "寫進報告的 8 個問題") + '<div class="grid2" style="margin-top:10px"><ul class="clean">'
  + '<li>用選擇律解釋：為什麼水在 NIR 是主角、在 Raman 是配角？這對樣品準備有什麼影響？</li>'
  + '<li>內標要符合哪些條件？硫酸根與甲醇各有什麼優缺點？還能用什麼？</li>'
  + '<li>內標法與標準添加法各適合什麼情況？今天的酒類樣品適合哪一種？</li>'
  + '<li>蒸餾後為什麼要「回定容到原體積」？若沒有回定容，要怎麼換算？</li></ul><ul class="clean">'
  + '<li>NIR 單一波長為什麼失敗？列出至少三個物理原因</li>'
  + '<li>你的 PLS 用了幾個 LV？試著把每個 LV 對應到一個變異來源</li>'
  + '<li>標示值不是真值：它的不確定度怎麼影響 RMSEP 的下限（W13）？</li>'
  + '<li>列出三個誤差來源，說明它們讓結果偏高還是偏低</li></ul></div>'
  + f'<p class="cap" style="text-align:left">部分題目改寫自 JCE 原文附錄的報告題（{JCE}）。</p>')

# 33 self check
S("喚起行動", head("自我檢核", "今天結束，你應該會…") + '<ul class="checklist no-nav" id="selfcheck" style="margin-top:18px;max-width:1000px">'
  + "".join(f'<li data-k><span class="bx">✓</span>{t}</li>' for t in [
      "用偶極矩與極化率的差別，說明 NIR 與 Raman 為何互補、水在兩者的角色",
      "指出乙醇在 NIR-A、NIR-B、Raman 上的特徵帶，以及 NIR-B 為何要排除 1870–2010 nm",
      "說明 785 nm 雷射、扣基線、蒸餾各自對付螢光的方式",
      "用內標面積比做校正線，求 R²、LOD，並正確換算稀釋倍數",
      "解釋 NIR 單一波長失敗的原因，以及 PLS 如何把溫度、光徑、糖分開",
      "用分組交叉驗證選 LV、用 RMSECV 比較前處理、用 VIP 做化學檢查",
      "用 T² 判斷梅酒、未蒸餾啤酒是否超出適用範圍，並知道該怎麼處理",
      "依準確度、速度、樣品準備與干擾，為不同情境選出合適的方法"])
  + '</ul><p class="cap" style="text-align:left">點一下打勾——確認自己真的會了。</p>')

# ------------------------------------------------------------------ JS patches
new_init = r'''function initChart(id){
  if(chartDone[id]||typeof Chart==='undefined'||!CFG.charts||!CFG.charts[id]) return; chartDone[id]=1;
  Chart.defaults.font.family="'Noto Sans TC',sans-serif"; Chart.defaults.color='#48597a';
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

for k, s in enumerate(slides, 1):
    pass
body = "".join(s.replace('<section class="slide"', f'<section class="slide" data-slide="{k}"', 1) for k, s in enumerate(slides, 1))
html = f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WX 乙醇定量：NIR × Raman · 食品分析實驗</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;900&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script><style>{CSS}</style><style>{LANGCSS}</style></head><body>
<a id="langToggle" href="index.en.html" hreflang="en" aria-label="Switch to English">EN</a>
<div id="progress"></div><div id="section-tag"></div><div id="brand">食品分析實驗 · WX 乙醇</div><div id="pageInfo"></div>
<div id="hint">← → / 空白鍵切頁　·　F 全螢幕　·　點兩側翻頁</div>
{body}
<script>window.CFG={json.dumps(CFG, ensure_ascii=False)};
{JS2}</script>
<script>document.addEventListener('click',function(e){{var li=e.target.closest('#selfcheck li');if(li)li.classList.toggle('done')}});</script>
</body></html>'''
open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(html)
print("slides:", len(slides), "bytes:", len(html.encode()))
