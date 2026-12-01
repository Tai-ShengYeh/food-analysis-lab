# -*- coding: utf-8 -*-
"""食品分析實驗：每週形成性評量（Colab／Jupyter 共用，只用標準函式庫）。

    import fa_check
    fa = fa_check.start("學號", nb=4)
    fa.show("P")                      # 預測題（先投票，不公布答案）
    fa.answer("P", "B", 信心=3)
    fa.answer("N1", 0.1015, 信心=4)   # 數字題，立即回饋；每個人的數字不同
    fa.hint("N1")                     # 提示分三層，不扣分
    fa.answer("P2", "C", 信心=4)      # 討論後再投一次，這次公布解釋
    fa.reflect(主張="…", 證據="…", 理由="…", 最不懂="…")
    fa.submit()                       # 存成一個 .json，上傳到 Classroom

這是形成性評量：答案算得出來、也看得到原始碼，因此只計「有沒有認真嘗試」，
不拿來當考試成績。總結性評量請用 SA_final_practical.ipynb（個人數據由老師另外發）。
"""
import hashlib
import json
import os
import random
import re
from datetime import datetime

VERSION = "1.0"
LETTERS = "ABCD"


def _mean(a):
    return sum(a) / len(a)


def _sd(a):
    m = _mean(a)
    return (sum((x - m) ** 2 for x in a) / (len(a) - 1)) ** 0.5


def num(text, ans, unit, wrong, hints, why, rel=0.01, abs_=0.0):
    """數字題。wrong = [(錯誤值, 迷思代碼, 給學生的提醒)]。"""
    return dict(kind="num", text=text, ans=ans, unit=unit, wrong=wrong,
                hints=hints, why=why, rel=rel, abs=abs_)


def mcq(text, opts, why):
    """選擇題。opts = [(選項文字, 迷思代碼)]，第一個是正解（代碼 None）。"""
    return dict(kind="mcq", text=text, opts=opts, why=why)


# ───────────────────────── 題庫 ─────────────────────────
# 每週 3 題：P（觀念，前後各投一次）、N1、N2（個人化數字題）

def w01(R):
    nominal = 10.0
    while True:
        v = [round(9.965 + R.uniform(-0.006, 0.006), 3) for _ in range(5)]
        m, s = _mean(v), _sd(v)
        if s > 0.002:
            break
    sp = s * (4 / 5) ** 0.5
    half = 2.776 * s / 5 ** 0.5
    return {
        "P": mcq("某支 10 mL Class A 吸管（公差 ±0.02 mL）重複 10 次，平均 9.970 mL、SD 0.003 mL。怎麼描述最正確？",
                 [("精密但不準確，像有系統誤差", None),
                  ("準確且精密，因為 SD 很小", "SD小就準確"),
                  ("準確但不精密，因為平均接近 10", "平均接近就準確"),
                  ("重複次數再多一點，平均就會回到 10.000", "重複可消除系統誤差")],
                 "SD 小＝精密；偏差 −0.030 mL 超出公差 ±0.02 mL＝不準確。重複只能縮小隨機誤差，消不掉系統誤差。"),
        "N1": num(f"你校正 10 mL 吸管五次，換算體積為 {v} mL。樣本標準差 SD 是多少 mL？（4 位小數）",
                  s, "mL", [(sp, "SD除以n", "你可能除以 n（母體 SD）。五次重複是樣本，要除以 n − 1（Excel 用 STDEV.S）。"),
                            (s / m * 100, "RSD當SD", "這是 RSD%，題目要的是 SD（mL）。")],
                  ["先算平均，再算每個值和平均的差。", "SD = √[Σ(xᵢ − x̄)² ÷ (n − 1)]，n = 5。", f"平均 = {m:.4f}，Σ(xᵢ − x̄)² = {s*s*4:.3e}。"],
                  f"SD = {s:.4f} mL", rel=0.03),
        "N2": num(f"同一組數據，平均值的 95% 信賴區間半寬是多少 mL？（t₀.₉₇₅,₄ = 2.776；4 位小數）",
                  half, "mL", [(2.776 * s, "CI忘記除根號n", "你可能忘了除以 √n。信賴區間是「平均」的不確定，要用 SD/√n。"),
                               (1.96 * s / 5 ** 0.5, "小樣本用1.96", "n = 5 很小，要用 t 值 2.776，不是 1.96。")],
                  ["信賴區間半寬 = t × 平均的標準誤。", "標準誤 = SD ÷ √n。", f"2.776 × {s:.4f} ÷ √5"],
                  f"半寬 = {half:.4f} mL", rel=0.03),
    }


def w02(R):
    pan = round(R.uniform(22.1, 22.9), 4)
    wet = round(R.uniform(3.8, 4.6), 4)
    frac = R.uniform(0.15, 0.24)
    dry = round(wet * (1 - frac), 4)
    water = wet - dry
    wb, db = water / wet * 100, water / dry * 100
    w1 = round(R.uniform(12.35, 12.45), 4)
    d = round(R.uniform(0.0022, 0.0048), 4)
    return {
        "P": mcq("牛肉乾和龍眼乾的水分都約 20%。哪一個比較容易發黴？",
                 [("要看水活性 aw，水分相同不代表 aw 相同", None),
                  ("一樣，因為水分含量一樣", "水分等於水活性"),
                  ("蛋白質多的一定先發黴", "以營養判斷"),
                  ("糖多的一定先發黴，因為糖是微生物的養分", "糖一定促進發黴")],
                 "微生物能用的是自由水，用 aw 表示。鹽和糖會結合水、降低 aw，所以同樣 20% 水分，aw 可以差很多。"),
        "N1": num(f"空盤 {pan:.4f} g；盤＋樣品 {pan+wet:.4f} g；乾燥恆重後盤＋乾樣品 {pan+dry:.4f} g。濕基水分是多少 %？（2 位小數）",
                  wb, "%", [(db, "濕基乾基混淆", "這是乾基（分母用乾樣品重）。濕基的分母是乾燥前的樣品重。"),
                            (water / (pan + wet) * 100, "忘記扣空盤", "分母好像把盤重也算進去了，要先扣空盤。"),
                            (dry / wet * 100, "算成固形物", "這是固形物 %。水分 = 失去的重量。")],
                  ["失去的重量就是水。", "濕基% = 水重 ÷ 乾燥前樣品重 × 100。", f"水重 = {water:.4f} g，樣品重 = {wet:.4f} g。"],
                  f"濕基 = {wb:.2f}%；乾基 = {db:.2f}%", rel=0.003),
        "N2": num(f"恆重判斷：第 2 次秤重 {w1:.4f} g，第 3 次 {w1-d:.4f} g。兩次差多少 mg？（規則：差 ≤ 2 mg 才算恆重）",
                  d * 1000, "mg", [(d, "g與mg混淆", "這是 g，題目問 mg：要 × 1000。"),
                                   (d * 100, "單位換算錯", "g → mg 是 × 1000，不是 × 100。")],
                  ["先相減。", "1 g = 1000 mg。", f"{d:.4f} g × 1000"],
                  f"差 {d*1000:.1f} mg > 2 mg，還沒恆重，要再烘一次再秤。", rel=0.01, abs_=0.06),
    }


def w03(R):
    df = R.choice([20, 25, 50])
    read = R.randrange(820, 1180, 10)
    na = read * df / 1e4
    nacl = na * 2.542
    base, add = R.randrange(240, 340, 5), 200
    rec = R.uniform(0.70, 0.85)
    spiked = round(base + add * rec)
    rec = (spiked - base) / add * 100
    return {
        "P": mcq("鈉離子計的標準添加回收率只有 76%。最合理的解讀是？",
                 [("有基質干擾或損失，結果可能偏低，要找原因", None),
                  ("儀器的精密度很差", "回收率等於精密度"),
                  ("樣品本來就含很多鈉", "回收率等於含量"),
                  ("把結果直接除以 0.76 就可以放心報告", "直接校正回收率")],
                 "回收率看準確度。76% 在 90–110% 以外，要先找原因（稀釋、電極污染、基質效應）再重做，不能只用數字補回去。"),
        "N1": num(f"醬油稀釋 1:{df}（總體積 ÷ 取樣體積 = {df}），鈉離子計讀數 {read} ppm（mg/L）。原醬油的 NaCl 當量是多少 g/100 mL？（2 位小數；Na→NaCl × 2.542）",
                  nacl, "g/100 mL", [(na, "鈉當成鹽", "這是鈉（Na）的濃度，還要 × 2.542 才是 NaCl 當量。"),
                                     (nacl / df, "忘記稀釋倍數", "好像忘了乘回稀釋倍數。"),
                                     (nacl * 10, "L與100mL混淆", "這是 g/L；換成 g/100 mL 要再 ÷ 10。"),
                                     (nacl * 1e4, "mg與g混淆", "單位還在 mg/L，要換成 g/100 mL。")],
                  ["先乘回稀釋倍數，得到原醬油的 mg/L。", "mg/L ÷ 10000 = g/100 mL。", f"{read} × {df} ÷ 10000 = {na:.3f} g Na/100 mL"],
                  f"{na:.3f} × 2.542 = {nacl:.2f} g/100 mL", rel=0.01),
        "N2": num(f"加標前讀數 {base} ppm，加標後 {spiked} ppm，加標量 {add} ppm。回收率是多少 %？（1 位小數）",
                  rec, "%", [(spiked / add * 100, "忘記扣未加標", "要先扣掉加標前的讀數。"),
                             (spiked / (base + add) * 100, "回收率分母錯", "分母是加標量，不是「加標前＋加標量」；用總量會讓回收率看起來太好。")],
                  ["回收率問的是：加進去的，量回來多少？", "(加標後 − 加標前) ÷ 加標量 × 100。", f"({spiked} − {base}) ÷ {add} × 100"],
                  f"回收率 {rec:.1f}%，不在 90–110% 內。", rel=0.005),
    }


def w04(R):
    mg = R.randrange(4700, 5300) / 10
    v = round(mg / 204.22 / R.uniform(0.098, 0.104), 2)
    n = mg / 204.22 / v
    vs, vt = 5.00, round(R.uniform(6.8, 8.6), 2)
    ta = vt * n * 64.04 / (1000 * vs) * 100
    return {
        "P": mcq("手動滴定與自動滴定測同一批樣品，相關係數 r = 0.999。可以說兩種方法結果一致嗎？",
                 [("不行，r 看不出固定偏差，要看 Bland–Altman 或配對 t 檢定", None),
                  ("可以，r 很接近 1 就是一致", "r等於一致"),
                  ("可以，只要兩者的 SD 差不多", "SD相同等於一致"),
                  ("要用獨立樣本 t 檢定，因為是兩種方法", "配對當獨立")],
                 "全部多 0.5 mL，r 仍然是 1。r 只說「一起變大變小」。比方法要看成對的差值：平均差（偏差）與界限。"),
        "N1": num(f"KHP 秤得 {mg:.1f} mg（204.22 g/mol，1:1 反應），滴定用去 NaOH {v:.2f} mL。N(NaOH) 是多少？（4 位小數）",
                  n, "N", [(n * 1000, "mg沒換g", "大了 1000 倍：mL 換成 L 了，但 KHP 還是 mg。要嘛都換（g 配 L），要嘛都不換（mg 配 mL）。"),
                           (n / 1000, "mL沒換L", "小了 1000 倍：KHP 換成 g 了，但體積還是 mL。"),
                           (1 / n, "公式顛倒", "你把分子分母倒過來了。")],
                  ["mmol KHP = mg ÷ 204.22。", "NaOH 的 mmol = N × mL，而且 1:1。", f"N = {mg:.1f} ÷ 204.22 ÷ {v:.2f}"],
                  f"N = {n:.4f}。檢查合理性：課程配的是約 0.1 N，算出 33 或 0.0001 就一定是單位錯。", rel=0.003),
        "N2": num(f"用這瓶 NaOH（N = {n:.4f}）滴定 {vs:.2f} mL 柳橙汁，用去 {vt:.2f} mL。可滴定酸（檸檬酸，當量重 64.04）是多少 g/100 mL？（3 位小數）",
                  ta, "g/100 mL", [(ta * 192.12 / 64.04, "用分子量當當量重", "檸檬酸有 3 個可滴定的 H⁺，當量重是 64.04，不是 192.12。"),
                                   (ta / 100, "忘記乘100", "這是 g/mL，還要 × 100。"),
                                   (ta * 10, "單位換算錯", "這是 g/L，換成 g/100 mL 要 ÷ 10。"),
                                   (ta * 60.05 / 64.04, "當量重選錯酸", "60.05 是醋酸；柳橙汁以檸檬酸計，用 64.04。")],
                  ["酸的 meq = N × mL。", "mg = meq × 當量重。", f"{n:.4f} × {vt:.2f} × 64.04 ÷ 1000 ÷ {vs:.2f} × 100"],
                  f"{ta:.3f} g/100 mL", rel=0.005),
    }


def w05(R):
    w = R.randrange(480, 560)
    nh = 0.1000
    vb = round(R.uniform(0.15, 0.35), 2)
    vs = round(vb + w * R.uniform(0.0395, 0.0415) / (nh * 14.007), 2)
    pn = (vs - vb) * nh * 14.007 / w * 100
    p = pn * 6.38
    mel = round(R.uniform(0.10, 0.50), 2)
    up = mel * 0.6664 * 6.38
    return {
        "P": mcq("奶粉摻了三聚氰胺，凱氏法測出的蛋白質會？",
                 [("偏高，因為凱氏法量的是總氮，分不出氮的來源", None),
                  ("不變，因為三聚氰胺不是蛋白質", "凱氏法量蛋白質"),
                  ("偏低，因為奶粉被稀釋了", "只想到稀釋"),
                  ("不一定，換算係數用 6.38 就能排除", "係數可排除非蛋白氮")],
                 "凱氏法：總氮 × 係數。三聚氰胺含氮約 66.6%，加 1% 就讓表觀蛋白質多約 4 個百分點。"),
        "N1": num(f"全脂奶粉 {w} mg，樣品用 HCl {vs:.2f} mL，空白 {vb:.2f} mL，N(HCl) = {nh:.4f}。蛋白質是多少 %？（乳品係數自己選；2 位小數）",
                  p, "%", [(pn * 6.25, "係數用6.25", "6.25 是一般係數；乳品要用 6.38。"),
                           (pn * 5.7, "係數用5.7", "5.7 是小麥；乳品要用 6.38。"),
                           (vs * nh * 14.007 / w * 638, "忘記扣空白", "忘了扣試劑空白，結果會偏高。"),
                           (pn, "停在%N", "這是 %N，還要乘換算係數。")],
                  ["%N = (Vs − Vb) × N × 14.007 ÷ mg × 100。", "乳品係數 6.38。", f"%N = {pn:.3f}"],
                  f"{pn:.3f} × 6.38 = {p:.2f}%", rel=0.003),
        "N2": num(f"每 100 g 奶粉混入 {mel:.2f} g 三聚氰胺（含氮 66.64%），表觀蛋白質會虛增多少百分點？（係數 6.38；不計稀釋；2 位小數）",
                  up, "百分點", [(mel * 6.38, "忘記含氮率", "要先乘三聚氰胺的含氮率 66.64%。"),
                                (mel * 0.6664, "忘記換算係數", "這是 %N 的增量，還要 × 6.38。"),
                                (mel, "當成蛋白質", "三聚氰胺不是 1:1 變成蛋白質，先算多了多少氮。")],
                  ["先算多了多少 %N。", "再乘 6.38。", f"{mel:.2f} × 0.6664 × 6.38"],
                  f"虛增 {up:.2f} 個百分點", rel=0.02, abs_=0.011),
    }


def w06(R):
    flask = round(R.uniform(108, 112), 4)
    s = round(R.uniform(2.9, 3.4), 4)
    fat = round(s * R.uniform(0.33, 0.38), 4)
    blank = round(R.uniform(0.0015, 0.0035), 4)
    m = round(R.uniform(2.0, 4.0), 1)
    db = (fat - blank) / s * 100
    tgt = R.choice([1.5, 2.0, 2.5, 3.0])
    tot = R.choice([100, 200, 250])
    cr = (tgt - 0.5) / (40 - 0.5) * tot
    return {
        "P": mcq("五組都用直接 Soxhlet 測全脂奶粉，結果很接近（RSD 2%），但比標示低了好幾個百分點。最可能是？",
                 [("奶粉脂肪被蛋白質與乳糖包覆，溶劑進不去，是方法偏差", None),
                  ("五組都很精密，所以標示一定寫錯", "精密等於準確"),
                  ("隨機誤差，多做幾次平均就會接近標示", "重複可消除系統誤差"),
                  ("萃取時間太長，脂肪分解了", "怪操作不怪方法")],
                 "五組一致偏低＝系統誤差。要先酸或鹼水解破壞包覆（Röse–Gottlieb、Mojonnier）。"),
        "N1": num(f"空瓶 {flask:.4f} g；瓶＋脂肪 {flask+fat:.4f} g；溶劑空白殘留 {blank:.4f} g；乾樣品 {s:.4f} g。扣空白後的粗脂肪（乾基）是多少 %？（2 位小數）",
                  db, "%", [(fat / s * 100, "忘記扣空白", "忘了扣溶劑空白，結果偏高。"),
                            ((fat + blank) / s * 100, "空白加反", "空白要減，不是加。")],
                  ["脂肪重 = (瓶＋脂肪) − 空瓶 − 溶劑空白。", "除以乾樣品重 × 100。", f"脂肪 = {fat:.4f} − {blank:.4f} g"],
                  f"{db:.2f}%（乾基）；若水分 {m}%，濕基 = {db*(1-m/100):.2f}%", rel=0.0004, abs_=0.011),
        "N2": num(f"用 40% 鮮奶油和 0.5% 脫脂乳調 {tot} kg 的 {tgt}% 牛乳，需要多少 kg 鮮奶油？（2 位小數）",
                  cr, "kg", [(tot - cr, "兩邊顛倒", "這是脫脂乳的量，Pearson square 的兩個角要交叉看。"),
                             (tgt / 40 * tot, "忽略脫脂乳脂肪", "脫脂乳也有 0.5% 脂肪，不能當作 0。"),
                             ((tgt - 0.5) / 40 * tot, "分母沒減低脂", "分母是 40 − 0.5。")],
                  ["做脂肪的質量平衡。", "(目標 − 低) ÷ (高 − 低) × 總量。", f"({tgt} − 0.5) ÷ (40 − 0.5) × {tot}"],
                  f"{cr:.2f} kg 鮮奶油，{tot-cr:.2f} kg 脫脂乳", rel=0.003),
    }


def w07(R):
    m = round(R.uniform(0.0088, 0.0102), 4)
    b = round(R.uniform(0.012, 0.030), 3)
    A = round(R.uniform(0.40, 0.60), 3)
    df = R.choice([500, 2000])
    c = (A - b) / m
    g = c * df * 1e-4
    bl = round(R.uniform(0.0030, 0.0060), 4)
    lod = 3.3 * bl / m
    return {
        "P": mcq("檢量線 R² = 0.999，但殘差圖兩端偏負、中間偏正。該怎麼解讀？",
                 [("可能有彎曲，不能只靠 R²；考慮縮小範圍或用二次曲線", None),
                  ("沒問題，R² 超過 0.995 就合格", "R2高就線性"),
                  ("殘差有正有負，所以是隨機的", "看不懂殘差圖"),
                  ("刪掉兩端的點，R² 會更高就好", "為了R2刪點")],
                 "有規律的弧形殘差＝直線模型系統性地錯。R² 高不代表線性。"),
        "N1": num(f"檢量線 A = {m:.4f} C + {b:.3f}（C：µg/mL）。樣品稀釋 {df} 倍後吸光值 {A:.3f}，總醣是多少 g/100 mL？（2 位小數）",
                  g, "g/100 mL", [(A / m * df * 1e-4, "忘記扣截距", "忘了減截距 b。"),
                                  (g / df, "忘記稀釋倍數", "忘了乘稀釋倍數。"),
                                  (g * 10, "單位換算錯", "差 10 倍：µg/mL × 10⁻⁴ 才是 g/100 mL。"),
                                  (c, "停在反應液濃度", "這是反應液的 µg/mL，還要乘稀釋倍數並換單位。")],
                  ["先用檢量線反算 C。", "C = (A − b) ÷ m，再 × 稀釋倍數 × 10⁻⁴。", f"C = {c:.2f} µg/mL"],
                  f"{c:.2f} × {df} × 10⁻⁴ = {g:.2f} g/100 mL", rel=0.006),
        "N2": num(f"空白重複讀值的 SD = {bl:.4f}，斜率同上（{m:.4f}）。LOD（3.3σ/斜率）是多少 µg/mL？（2 位小數）",
                  lod, "µg/mL", [(10 * bl / m, "LOD與LOQ混淆", "這是 LOQ（10σ/斜率）。"),
                                 (3.3 * bl, "忘記除斜率", "還沒除以斜率，單位仍是吸光值。"),
                                 (3.3 * m / bl, "公式顛倒", "σ 在分子、斜率在分母。")],
                  ["LOD 是「最低能偵測到」的濃度。", "3.3 × σ ÷ 斜率。", f"3.3 × {bl:.4f} ÷ {m:.4f}"],
                  f"LOD = {lod:.2f} µg/mL", rel=0.01),
    }


def w08(R):
    ass = round(R.uniform(25.2, 25.8), 2)
    sig = round(R.uniform(0.35, 0.45), 2)
    while True:
        x = round(ass - sig * R.uniform(2.1, 3.9), 2)
        z = (x - ass) / sig
        if 2.1 < abs(z) < 2.9 or 3.1 < abs(z) < 3.9:
            break
    u = [round(R.uniform(0.2, 0.4), 2), round(R.uniform(0.6, 1.0), 2), round(R.uniform(0.3, 0.6), 2)]
    uc = sum(t * t for t in u) ** 0.5
    return {
        "P": mcq("全班五組脂肪的 z-score 都在 ±1 內，但資料庫與標示都比全班高很多。結論是？",
                 [("z-score 用全班當參考，全班一起偏掉時看不出來", None),
                  ("全班都滿意，所以結果準確", "z滿意等於準確"),
                  ("資料庫一定過時了", "否定參考值"),
                  ("要刪掉離資料庫最遠的那一組", "任意刪數據")],
                 "z-score 比的是「和大家比」。指定值若來自全班中位數，共同的方法偏差會被藏起來，要另外對照參考品或資料庫。"),
        "N1": num(f"指定值 {ass:.2f}%，σpt = {sig:.2f}%，你這組測得 {x:.2f}%。z-score 是多少？（2 位小數，注意正負）",
                  z, "", [(-z, "z正負顛倒", "方向反了：(你的值 − 指定值)。偏低要是負的。"),
                          (x - ass, "忘記除sigma", "還要除以 σpt。"),
                          ((x - ass) / ass * 100, "算成相對誤差", "這是相對誤差 %，z 要除以 σpt。")],
                  ["z 是「偏離幾個 σ」。", "(x − 指定值) ÷ σpt。", f"({x:.2f} − {ass:.2f}) ÷ {sig:.2f}"],
                  f"z = {z:.2f} → " + ("可疑（2 < |z| < 3）" if abs(z) < 3 else "不滿意（|z| ≥ 3）"), rel=0.01, abs_=0.006),
        "N2": num(f"不確定度預算（相對標準不確定度，%）：秤重 {u[0]}、滴定 {u[1]}、空白 {u[2]}。擴充不確定度 U（k = 2）是多少 %？（2 位小數）",
                  2 * uc, "%", [(2 * sum(u), "直接相加", "不確定度要平方相加再開根號，不是直接相加。"),
                                (uc, "忘記乘k", "這是合併標準不確定度，U 還要 × 2。"),
                                (2 * uc * uc, "忘記開根號", "平方相加後要開根號。")],
                  ["先合併，再擴充。", "uc = √(Σu²)，U = 2uc。", f"uc = {uc:.3f}%"],
                  f"U = {2*uc:.2f}%。貢獻最大的是滴定，改善它才有感。", rel=0.01),
    }


def w09(R):
    y = [round(R.uniform(0.2, 0.4), 2), round(R.uniform(0.5, 0.7), 2), round(R.uniform(1.0, 1.4), 2)]
    m, s = _mean(y), _sd(y)
    snv = (y[2] - m) / s
    a = [round(R.uniform(0.1, 0.9), 2) for _ in range(4)]
    b = [round(x * 0.6 + R.uniform(0.08, 0.30), 2) for x in a]
    dot = sum(p * q for p, q in zip(a, b))
    cos = dot / (sum(p * p for p in a) ** 0.5 * sum(q * q for q in b) ** 0.5)
    ma, mb = _mean(a), _mean(b)
    r = sum((p - ma) * (q - mb) for p, q in zip(a, b)) / (
        (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5)
    return {
        "P": mcq("用光譜庫比對未知粉末，第一名相關係數 0.93、第二名 0.92。該怎麼下結論？",
                 [("分數太接近，要疊圖確認，也可能是混合物", None),
                  ("就是第一名，因為分數最高", "最高分就是答案"),
                  ("0.93 超過 0.9，所以純度 93%", "相似度等於純度"),
                  ("換一種前處理，直到第一名分數變高為止", "調到滿意為止")],
                 "相似度不是純度，也不是機率。第一、二名接近時要回去看峰，考慮混合物（下一步 NNLS）。"),
        "N1": num(f"某光譜只取三點，強度 {y}。做 SNV（減平均、除以樣本 SD）後，第三點是多少？（3 位小數）",
                  snv, "", [((y[2] - m) / (s * (2 / 3) ** 0.5), "SD除以n", "這裡用的是樣本 SD（除以 n − 1）。"),
                            (y[2] - m, "只做平均置中", "只減了平均，還要除以 SD。"),
                            (y[2] / s, "忘記減平均", "要先減平均。")],
                  ["SNV 用「這條光譜自己」的平均與 SD。", "(y₃ − ȳ) ÷ s。", f"ȳ = {m:.4f}，s = {s:.4f}"],
                  f"{snv:.3f}。SNV 讓每條光譜平均 0、SD 1，消掉散射造成的高低差。", rel=0.01),
        "N2": num(f"兩條光譜 a = {a}，b = {b}。cosine 相似度是多少？（3 位小數）",
                  cos, "", [(dot, "忘記正規化", "這是內積，還要除以兩條的長度。"),
                            (r, "cosine與r混淆", "這是 Pearson r（有先減平均）。cosine 不減平均。")] if abs(r - cos) > 0.01 else
                  [(dot, "忘記正規化", "這是內積，還要除以兩條的長度。")],
                  ["a·b ÷ (|a||b|)。", "長度 = √Σx²。", f"a·b = {dot:.4f}"],
                  f"cosine = {cos:.3f}。縮放不影響它，平移會。", rel=0.003),
    }


def w10(R):
    ev = [round(R.uniform(7, 9.5), 1), round(R.uniform(2.4, 3.6), 1), round(R.uniform(0.7, 1.2), 1),
          round(R.uniform(0.3, 0.6), 1), round(R.uniform(0.1, 0.25), 2)]
    tot = sum(ev)
    ex = (ev[0] + ev[1]) / tot * 100
    t = [round(R.uniform(1.6, 2.6), 2), round(R.uniform(-3.6, -2.4), 2)]
    lam = [round(R.uniform(5, 8), 1), round(R.uniform(1.2, 2.0), 1)]
    t2 = t[0] ** 2 / lam[0] + t[1] ** 2 / lam[1]
    return {
        "P": mcq("PCA 分數圖上有一個花生油重複離同伴很遠。第一步該做什麼？",
                 [("回頭看原始光譜與量測紀錄，找得到原因再決定", None),
                  ("直接刪掉，圖會比較漂亮", "任意刪數據"),
                  ("不管它，PCA 本來就會有離群點", "忽略離群"),
                  ("增加主成分數，直到它回到群裡", "調到滿意為止")],
                 "離群是線索，不是垃圾。查氣泡、比色管、雜散光；確認是量測問題、寫下理由，才移除或重測。"),
        "N1": num(f"五個主成分的特徵值 {ev}。PC1＋PC2 解釋了多少 %？（1 位小數）",
                  ex, "%", [(ev[0] / tot * 100, "只算PC1", "這只有 PC1。"),
                            (ev[0] + ev[1], "忘記除總和", "特徵值要除以總和才是比例。"),
                            ((ev[0] ** 2 + ev[1] ** 2) / sum(e * e for e in ev) * 100, "特徵值再平方", "特徵值已經是變異量，不用再平方。")],
                  ["比例 = 部分 ÷ 全部。", "(λ₁ + λ₂) ÷ Σλ × 100。", f"Σλ = {tot:.2f}"],
                  f"{ex:.1f}%", rel=0.004),
        "N2": num(f"某樣品的分數 t₁ = {t[0]}，t₂ = {t[1]}，兩個 PC 的變異 λ = {lam}。Hotelling T² 是多少？（2 位小數）",
                  t2, "", [(t[0] / lam[0] + t[1] / lam[1], "忘記平方", "分數要先平方。"),
                           (t[0] ** 2 + t[1] ** 2, "忘記除λ", "要除以各 PC 的變異 λ，不然 PC1 會主宰。")],
                  ["T² 衡量離模型中心多遠（考慮各 PC 的寬窄）。", "Σ tₐ² ÷ λₐ。", f"{t[0]}² ÷ {lam[0]} + ({t[1]})² ÷ {lam[1]}"],
                  f"T² = {t2:.2f}", rel=0.01),
    }


def w11(R):
    y = [round(R.uniform(3.8, 7.2), 2) for _ in range(5)]
    e = [round(R.choice([-1, 1]) * R.uniform(0.05, 0.22), 2) for _ in range(5)]
    e[0] = abs(e[0])
    e[1] = -abs(e[1])
    p = [round(a + b, 2) for a, b in zip(y, e)]
    e = [a - b for a, b in zip(p, y)]
    rm = (sum(x * x for x in e) / 5) ** 0.5
    bias, mae = _mean(e), _mean([abs(x) for x in e])
    sd = round(R.uniform(0.70, 1.10), 2)
    rp = round(R.uniform(0.20, 0.30), 2)
    return {
        "P": mcq("交叉驗證時，同一樣品的 3 次重複有的在訓練集、有的在驗證集。RMSECV 會？",
                 [("偏低（過度樂觀），因為驗證的樣品模型已經看過", None),
                  ("偏高，因為資料被拆散了", "拆散會變差"),
                  ("不變，重複就是獨立的數據", "重複等於獨立樣品"),
                  ("更可靠，因為訓練資料變多", "資料多就可靠")],
                 "重複不是新樣品。要用 sample_id 分組（LeaveOneGroupOut），整個樣品一起留出，才是「沒看過」。"),
        "N1": num(f"測試集真值 {y}，預測 {p}。RMSEP 是多少？（除以 n；3 位小數）",
                  rm, "%", [(mae, "算成平均絕對誤差", "這是平均絕對誤差（MAE），RMSEP 要平方再開根號。"),
                            (rm * rm, "忘記開根號", "還沒開根號。"),
                            (bias, "算成bias", "這是偏差（bias），正負會互相抵銷。")],
                  ["誤差 = 預測 − 真值。", "√[Σ誤差² ÷ n]。", f"Σ誤差² = {sum(x*x for x in e):.4f}"],
                  f"RMSEP = {rm:.3f}；bias = {bias:+.3f}", rel=0.015),
        "N2": num(f"測試集參考值的 SD = {sd}，RMSEP = {rp}。RPD 是多少？（2 位小數）",
                  sd / rp, "", [(rp / sd, "公式顛倒", "倒過來了：RPD = SD ÷ RMSEP。"),
                                ((sd / rp) ** 2, "多平方", "不用平方。")],
                  ["RPD：誤差和數據本身的分散比。", "SD ÷ RMSEP。", f"{sd} ÷ {rp}"],
                  f"RPD = {sd/rp:.2f}；分級：<2 不足、2–2.5 粗篩、2.5–3 篩選、3–5 品管定量、>5 優良。", rel=0.01),
    }


def w12(R):
    TP, FN = R.randrange(14, 19), R.randrange(2, 7)
    FP, TN = R.randrange(1, 6), R.randrange(70, 90)
    lam = [round(R.uniform(1.5, 2.2), 2), round(R.uniform(0.3, 0.5), 2)]
    x = [round(R.uniform(0.4, 0.9), 2) for _ in range(4)]
    h = [round(v + R.choice([-1, 1]) * R.uniform(0.03, 0.12), 2) for v in x]
    res = [a - b for a, b in zip(x, h)]
    q = sum(r * r for r in res)
    return {
        "P": mcq("新樣品換了另一台儀器量：T² 正常，Q 殘差遠超界限。該怎麼辦？",
                 [("模型解釋不了它，不採用預測；考慮重新校正或校正轉移", None),
                  ("T² 正常就可以採用預測值", "只看T2"),
                  ("Q 高代表濃度高，照樣報告", "Q等於濃度"),
                  ("刪掉這個樣品，不用記錄", "任意刪數據")],
                 "T² 看模型內離中心多遠；Q 看模型外的新變異。Q 超標＝模型沒看過這種光譜，預測不可信。"),
        "N1": num(f"某油品分類：TP = {TP}、FN = {FN}、FP = {FP}、TN = {TN}。敏感度是多少 %？（1 位小數）",
                  TP / (TP + FN) * 100, "%",
                  [(TN / (TN + FP) * 100, "敏感度與特異度混淆", "這是特異度。敏感度：真的是這一類的，抓到幾成？"),
                   (TP / (TP + FP) * 100, "敏感度與精確率混淆", "這是精確率（判成這一類的，有幾成是真的）。"),
                   ((TP + TN) / (TP + FN + FP + TN) * 100, "敏感度與正確率混淆", "這是整體正確率，類別不平衡時會騙人。")],
                  ["分母是「真的屬於這一類」的總數。", "TP ÷ (TP + FN)。", f"{TP} ÷ ({TP} + {FN})"],
                  f"{TP/(TP+FN)*100:.1f}%", rel=0.002),
        "N2": num(f"樣品光譜 x = {x}，PCA 重建 x̂ = {h}。Q 殘差（SPE）是多少？（4 位小數）",
                  q, "", [(q ** 0.5, "多開根號", "Q 是平方和，不用開根號。"),
                          (sum(abs(r) for r in res), "用絕對值", "要平方再相加。"),
                          (q / 4, "除以變數數", "不用除以變數數。")],
                  ["Q = 模型重建不回來的部分。", "Σ(x − x̂)²。", f"殘差 = {[round(r, 2) for r in res]}"],
                  f"Q = {q:.4f}", rel=0.02),
    }


def w13(R):
    tot = R.choice([2.000, 4.000, 5.000])
    asp, suc = R.sample([2.5, 5.0, 7.5, 10.0], 2)
    ery = (100 - asp - suc) / 100 * tot
    sl = round(R.uniform(0.020, 0.032), 4)
    sd = round(R.uniform(0.006, 0.011), 4)
    lod = 3.3 * sd / sl
    return {
        "P": mcq("市售代糖用模型預測出阿斯巴甜 0.4%，T² 與 Q 都正常，但 LOD 是 1.1%。報告要怎麼寫？",
                 [("寫「低於 LOD（< 1.1%）」，不報 0.4%", None),
                  ("寫 0.4%，因為 T² 與 Q 都正常", "忽略LOD"),
                  ("寫 0%，因為沒偵測到", "未檢出等於零"),
                  ("寫 1.1%，用 LOD 當結果", "LOD當結果")],
                 "低於 LOD 表示訊號和雜訊分不清：不是 0，也不能給數字，寫「< LOD」並附 LOD 值。"),
        "N1": num(f"配製 {tot:.3f} g 混合物：阿斯巴甜 {asp}%、三氯蔗糖 {suc}%、其餘赤藻糖醇。赤藻糖醇要秤幾 g？（4 位小數）",
                  ery, "g", [(tot * (1 - asp / 100), "只扣一種", "兩種甜味劑都要扣。"),
                             (ery * 1000, "g與mg混淆", "這是 mg，題目要 g。"),
                             (100 - asp - suc, "停在百分比", "這是 %，還要乘總重。")],
                  ["三者合計 100%。", "赤藻糖醇% = 100 − 兩種甜味劑。", f"{100-asp-suc}% × {tot:.3f} g"],
                  f"{ery:.4f} g。三者加起來固定 100%（封閉性），所以赤藻糖醇的波段 VIP 也會高。", rel=0.0005, abs_=0.00006),
        "N2": num(f"阿斯巴甜在低濃度端：訊號斜率 {sl:.4f}（每 1%），空白 SD {sd:.4f}。近似 LOD（3.3σ/斜率）是多少 %？（2 位小數）",
                  lod, "%", [(10 * sd / sl, "LOD與LOQ混淆", "這是 LOQ。"),
                             (3.3 * sd, "忘記除斜率", "還要除以斜率。"),
                             (3.3 * sl / sd, "公式顛倒", "σ 在分子、斜率在分母。")],
                  ["LOD 的單位是濃度。", "3.3σ ÷ 斜率。", f"3.3 × {sd} ÷ {sl}"],
                  f"LOD = {lod:.2f}%", rel=0.01),
    }


BANK = {1: w01, 2: w02, 3: w03, 4: w04, 5: w05, 6: w06, 7: w07, 8: w08,
        9: w09, 10: w10, 11: w11, 12: w12, 13: w13}
TITLE = {1: "容量器具校正", 2: "水分與水活性", 3: "灰分與鈉", 4: "滴定", 5: "凱氏蛋白質", 6: "粗脂肪",
         7: "糖與檢量線", 8: "能力試驗與品管", 9: "前處理與相似度", 10: "PCA", 11: "PLS", 12: "VIP／分類／離群",
         13: "代糖模型"}
STEPS = ["P", "N1", "N2", "P2"]


def clean_id(sid):
    sid = str(sid).strip().upper()
    if not re.fullmatch(r"[A-Z0-9_\-]{3,20}", sid):
        raise ValueError("學號只能用英文、數字、底線或連字號（3–20 字），例如 D00000000。")
    return sid


def build(sid, nb):
    """同一個學號、同一週，永遠得到同一組題目。"""
    seed = int(hashlib.sha256(f"{sid}|NB{nb:02d}|v1".encode()).hexdigest()[:12], 16)
    R = random.Random(seed)
    for _ in range(200):        # 迷思答案若太接近正解就重抽，避免「用錯方法卻判對」
        items = BANK[nb](R)
        if all(abs(w - it["ans"]) > 2.5 * max(abs(it["ans"]) * it["rel"], it["abs"], 0.5 * 10.0 ** -decimals(it))
               for it in items.values() if it["kind"] == "num" for w, _, _ in it["wrong"]):
            break
    else:
        raise RuntimeError("題目產生失敗，請回報老師。")
    for it in items.values():
        if it["kind"] == "mcq":
            order = list(range(4))
            R.shuffle(order)
            it["order"] = order
    return items


def decimals(it):
    """題目要求的小數位數（沒寫就當 1 位）。"""
    m = re.search(r"(\d) 位小數", it["text"])
    return int(m.group(1)) if m else 1


def diagnose(x, it):
    """找最接近的迷思答案；容許照題目位數四捨五入。"""
    hit = [(abs(x - w), t, m) for w, t, m in it["wrong"]
           if abs(x - w) <= max(abs(w) * 0.006, 0.51 * 10.0 ** -decimals(it))
           or (w and abs(x / w - 1) <= 0.02)]
    return min(hit)[1:] if hit else ("其他", None)


def near(x, t, it):
    return abs(x - t) <= max(abs(t) * it["rel"], it["abs"])


class Session:
    def __init__(self, sid, nb, 組=None, 工具="Colab", folder="."):
        self.sid, self.nb = clean_id(sid), int(nb)
        if self.nb not in BANK:
            raise ValueError("nb 請填 1–13（對應 NB01–NB13）。")
        self.items = build(self.sid, self.nb)
        self.path = os.path.join(folder, f"FA_NB{self.nb:02d}_{self.sid}.json")
        self.d = dict(version=VERSION, sid=self.sid, nb=self.nb, group=組, tool=工具,
                      start=self._now(), events=[], reflect=None, submit=None)
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.d = json.load(f)
            print(f"接續上次的紀錄（{len(self.d['events'])} 筆）。")
        print(f"NB{self.nb:02d} {TITLE[self.nb]}｜學號 {self.sid}｜你的數字和別人不同，可以討論做法。")

    @staticmethod
    def _now():
        return datetime.now().isoformat(timespec="seconds")

    def _save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.d, f, ensure_ascii=False, indent=1)

    def _ev(self, q, typ="answer"):
        return [e for e in self.d["events"] if e["q"] == q and e["type"] == typ]

    def _item(self, q):
        q = q.upper()
        if q not in STEPS:
            raise ValueError("題號請用 P、N1、N2 或 P2。")
        return q, self.items["P" if q == "P2" else q]

    def show(self, q):
        q, it = self._item(q)
        print(f"【{q}】{it['text']}")
        if it["kind"] == "mcq":
            for k, i in enumerate(it["order"]):
                print(f"   {LETTERS[k]}. {it['opts'][i][0]}")

    def hint(self, q):
        q, it = self._item(q)
        if it["kind"] != "num":
            print("觀念題沒有提示：先自己投票，再和同組討論。")
            return
        n = len(self._ev(q, "hint"))
        self.d["events"].append(dict(q=q, type="hint", level=min(n + 1, 3), t=self._now()))
        self._save()
        print(f"提示 {min(n + 1, 3)}／3：{it['hints'][min(n, 2)]}")

    def answer(self, q, value, 信心=None):
        q, it = self._item(q)
        if 信心 not in (1, 2, 3, 4):
            print("請加上 信心=1（猜的）、2（不太確定）、3（滿確定）或 4（非常確定），再執行一次。")
            return
        if q == "P" and self._ev("P"):
            print("預測題只投一次，已經記下來了。討論後請用 P2 再投一次。")
            return
        if q == "P2" and not self._ev("P"):
            print("請先回答 P（自己的預測），再做 P2。")
            return
        if it["kind"] == "mcq":
            v = str(value).strip().upper()
            if v not in LETTERS or len(v) != 1:
                print("請填 A、B、C 或 D。")
                return
            tag = it["opts"][it["order"][LETTERS.index(v)]][1]
            ok, msg = tag is None, None
        else:
            try:
                v = float(value)
            except (TypeError, ValueError):
                print("請填數字（不要加單位）。")
                return
            ok, tag, msg = near(v, it["ans"], it), None, None
            if not ok:
                tag, msg = diagnose(v, it)
        self.d["events"].append(dict(q=q, type="answer", value=v, ok=ok, tag=tag, conf=信心, t=self._now()))
        self._save()
        if q == "P":
            print("已記錄你的預測。先不公布答案：和同組比一比，互相說服，再用 P2 投一次。")
        elif q == "P2":
            first = self._ev("P")[0]["ok"]
            print(("✅ 正確。" if ok else "❌ 還不對。") + it["why"])
            if ok and not first:
                print("你在討論後改對了。把「是哪一句話說服你」寫進反思的理由。")
        elif ok:
            print(f"✅ 正確。{it['why']}")
        else:
            print("❌ " + (msg or "還不對。先檢查單位與數量級，或用 fa.hint(\"%s\") 看提示。" % q))
            if 信心 >= 3:
                print("   你很有信心但答錯了：這種題目最值得問老師，請寫進「最不懂」。")

    def reflect(self, 主張, 證據, 理由, 最不懂):
        r = dict(claim=主張.strip(), evidence=證據.strip(), reason=理由.strip(), muddiest=最不懂.strip())
        short = [k for k, v in zip(["主張", "證據", "理由", "最不懂"], r.values()) if len(v) < 5]
        if short:
            print("還沒寫完：" + "、".join(short) + "（每欄至少 5 個字）。")
            return
        if not re.search(r"\d", r["evidence"]):
            print("「證據」要引用至少一個數字（你的數據、圖上的值或檢定結果）。")
            return
        self.d["reflect"] = r
        self._save()
        print("已記錄。")

    def status(self):
        done = {q: bool(self._ev(q)) for q in STEPS}
        done["反思"] = bool(self.d["reflect"])
        print("　".join(f"{'✅' if v else '⬜'} {k}" for k, v in done.items()))
        return all(done.values())

    def submit(self, download=True):
        if not self.status():
            print("還有沒完成的部分（⬜）。答錯沒關係，有嘗試就算；補完再交。")
            return None
        self.d["submit"] = self._now()
        self._save()
        print(f"已存成 {os.path.basename(self.path)}，請上傳到 Classroom。")
        if download:
            try:
                from google.colab import files
                files.download(self.path)
            except ImportError:
                pass
        return self.path


def start(學號, nb, 組=None, 工具="Colab", folder="."):
    return Session(學號, nb, 組, 工具, folder)
