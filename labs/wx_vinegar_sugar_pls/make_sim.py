# 產生「醋＋糖 NIR」模擬數據（MicroNIR 908–1676 nm, 125 點），對應 sugar_vinegar_pls_v2 的設計與代號。
# 只用來測試分析工具與課前練習；不是實測數據。
import numpy as np, csv, os
rng = np.random.default_rng(20261217)
HERE = os.path.dirname(os.path.abspath(__file__))
wl = np.round(908.1 + 6.1944 * np.arange(125), 3)
G = lambda c, w: np.exp(-0.5 * ((wl - c) / w) ** 2)
WATER = 0.30 * G(970, 35) + 1.55 * G(1450, 55) + 0.25 * G(1190, 60) + 0.9 * G(1720, 60)
ACID = 0.0060 * G(1195, 35) + 0.0110 * G(1650, 40) + 0.0040 * G(1420, 70)          # 每 g/100 mL
SUGAR = {'sucrose': 0.0032 * G(1205, 45) + 0.0050 * G(1440, 75) + 0.0045 * G(1585, 55) + 0.0040 * G(1690, 50),
         'glucose': 0.0030 * G(1215, 45) + 0.0052 * G(1450, 75) + 0.0050 * G(1570, 55) + 0.0038 * G(1700, 50),
         'fructose': 0.0034 * G(1195, 45) + 0.0048 * G(1430, 75) + 0.0042 * G(1600, 55) + 0.0044 * G(1680, 50)}
OTHER = 0.0030 * G(1510, 80) + 0.0020 * G(1180, 50)                                   # 烏醋／巴薩米克的其他成分
VA, VS = 0.0095, 0.0063                                                                # 每 g/100 mL 取代的水體積分率

def spectrum(acid, sugar, stype='sucrose', other=0.0):
    shift = rng.normal(0, 0.4)                                                         # 液溫造成水峰位移
    w = np.interp(wl, wl + shift, WATER)
    a = w * (1 - VA * acid - VS * sugar) + acid * ACID + sugar * 0.25 * SUGAR[stype] + other * OTHER
    return a

def scan(base):
    return base * rng.normal(1, 0.004) + rng.normal(0, 0.002) + rng.normal(0, 0.0003, wl.size)

ACIDS, SUGS = (2, 4, 6, 8), (0, 5, 10, 20)
# 對到 v2 實際代號（依 v2 腳本輸出的拉丁方格）
v2 = {('C11'): (1, 2, 0), 'C04': (1, 4, 5), 'C02': (1, 6, 10), 'C15': (1, 8, 20), 'C14': (2, 2, 5), 'C08': (2, 4, 10), 'C09': (2, 6, 20),
      'C12': (2, 8, 0), 'C16': (3, 2, 10), 'C13': (3, 4, 20), 'C05': (3, 6, 0), 'C01': (3, 8, 5), 'C07': (4, 2, 20), 'C06': (4, 4, 0),
      'C10': (4, 6, 5), 'C03': (4, 8, 10)}
rows = [dict(sample=c, set='cal', group=g, category='calibration', sugar_type='sucrose', acid=a, sugar=s, other=0) for c, (g, a, s) in sorted(v2.items())]
test = [('T01', 'other-sugar', 'fructose', 5, 20, 0), ('T02', 'extrapolation', 'sucrose', 4, 40, 0), ('T03', 'off-grid', 'sucrose', 3, 15, 0),
        ('T04', 'other-sugar', 'glucose', 5, 20, 0), ('T05', 'commercial', 'sucrose', 4.2, 8, 1.0), ('T06', 'off-grid', 'sucrose', 7, 7.5, 0),
        ('T07', 'off-grid', 'sucrose', 5, 2.5, 0), ('T08', 'commercial', 'sucrose', 4.5, 0, 0.1), ('T09', 'commercial', 'sucrose', 6.0, 30, 3.0)]
rows += [dict(sample=c, set='test', group='', category=cat, sugar_type=st, acid=a, sugar=s, other=o) for c, cat, st, a, s, o in test]
names = {'T05': '烏醋（模擬）', 'T08': '白醋（模擬）', 'T09': '巴薩米克醋（模擬）'}
spec = []
for r in rows:
    base = spectrum(r['acid'] + rng.normal(0, 0.02), r['sugar'], r['sugar_type'], r['other'])
    for rep in (1, 2, 3):
        spec.append([f"{r['sample']}_{rep}"] + list(np.round(scan(base), 6)))
with open(os.path.join(HERE, 'data', 'sim_spectra_viavi.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['sample'] + [f'{x:.3f}' for x in wl]); w.writerows(spec)
hdr = ['sample', 'set', 'group', 'category', 'sugar_type', 'acid_g100mL', 'sugar_g100mL', 'PAL', 'note']
# PAL-30S 讀的是「醋酸當量」：糖約 1 °Bx／(g/100 mL)，再除以 0.43 → 每 1 g 糖讀值 +2.3；量程到 20
def pal(r):
    v = r['acid'] + 2.33 * r['sugar'] + rng.normal(0, 0.1)
    return round(v, 1) if v <= 20 else 'over'
for r in rows: r['pal'] = pal(r)
for fn, blind in (('sim_reference_teacher.csv', False), ('sim_reference_student.csv', True)):
    with open(os.path.join(HERE, 'data', fn), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(hdr)
        rs = np.random.default_rng(1)
        for r in rows:
            t = r['set'] == 'test'
            w.writerow([r['sample'], r['set'], r['group'], '' if blind and t else r['category'],
                        (names.get(r['sample'], r['sugar_type']) if not (blind and t) else ''),
                        '（盲樣）' if blind and t else r['acid'], '（盲樣）' if blind and t else r['sugar'],
                        r['pal'], '模擬數據'])
print('spectra rows', len(spec), 'wl', wl[0], wl[-1])

# 給分析工具「載入模擬數據」用（學生版主表：測試集真值隱藏；教師版另存）
import json
def read(fn): return open(os.path.join(HERE, 'data', fn), encoding='utf-8').read()
with open(os.path.join(HERE, 'data', 'demo.js'), 'w', encoding='utf-8') as f:
    f.write('// 由 make_sim.py 產生：醋＋糖 NIR 模擬數據（不是實測）\n')
    f.write('window.DEMO = ' + json.dumps({'spectra': read('sim_spectra_viavi.csv'), 'reference': read('sim_reference_student.csv'),
                                           'reference_teacher': read('sim_reference_teacher.csv')}, ensure_ascii=False) + ';\n')
