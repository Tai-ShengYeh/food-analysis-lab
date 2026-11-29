"""Build orange/ORX_ethanol_nir_raman.ows with Orange's own widgets, then reload and verify it.

Run with Orange's bundled Python (needs Orange 3.40 + Orange-Spectroscopy):
    "%LOCALAPPDATA%\\Programs\\Orange\\python.exe" make_orange_workflow.py

How it works: every widget is created headless, fed the real CSV, configured, and
its settings are packed by Orange itself (so context settings match the data).
The .ows is then parsed back, every widget is re-created from the saved settings
and the three flows are re-run; the RMSE values are printed for checking.
"""
import ast, base64, os, pickle, sys
from xml.sax.saxutils import escape, quoteattr

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np
import Orange
from orangewidget.tests.base import WidgetTest
from orangewidget.utils.filedialogs import RecentPath
from Orange.widgets.data.owfile import OWFile
from Orange.widgets.data.owselectrows import OWSelectRows
from Orange.widgets.data.owselectcolumns import OWSelectAttributes
from Orange.widgets.data.owfeatureconstructor import OWFeatureConstructor, ContinuousDescriptor, sanitized_name
from Orange.widgets.model.owpls import OWPLS
from Orange.widgets.model.owlinearregression import OWLinearRegression
from Orange.widgets.evaluate.owtestandscore import OWTestAndScore
from Orange.widgets.evaluate.owpredictions import OWPredictions
from Orange.widgets.visualize.owscatterplot import OWScatterPlot
from orangecontrib.spectroscopy.widgets.owpreprocess import OWPreprocess
from orangecontrib.spectroscopy.widgets.owintegrate import OWIntegrate
from orangecontrib.spectroscopy.widgets.owspectra import OWSpectra

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ORANGE_DIR = os.path.join(REPO, "orange")
OUT = os.path.join(ORANGE_DIR, "ORX_ethanol_nir_raman.ows")
CSV = {"raman": "wx_ethanol_raman.csv", "nirA": "wx_ethanol_nirA.csv", "nirB": "wx_ethanol_nirB.csv"}
LV = {"nirA": 5, "nirB": 6}            # same LV choice as the slides / NBX notebook
SG = {"window": 7, "polyorder": 2, "deriv": 0}
CUT = {"lowlim": 1865.0, "highlim": 2015.0, "inverse": True}   # "Remove" keeps the limits themselves, so 1865/2015 drops 1870–2010 nm exactly like NBX
INTEGRALS = [("orangecontrib.infrared.integrate.baseline", {"Low limit": 862.0, "High limit": 902.0}),
             ("orangecontrib.infrared.integrate.baseline", {"Low limit": 968.0, "High limit": 994.0})]


class _Harness(WidgetTest):
    def runTest(self):
        pass


_Harness.setUpClass()
H = _Harness()
H.setUp()


def project(cls):
    return "Orange-Spectroscopy" if cls.__module__.startswith("orangecontrib") else "Orange3"


def pack(w):
    d = w.settingsHandler.pack_data(w)
    d.pop("savedWidgetGeometry", None)
    return d


def wait(w):
    H.wait_until_finished(widget=w, timeout=60000)


def out(w, name):
    wait(w)
    return H.get_output(getattr(w.Outputs, name), widget=w)


def send(w, name, value):
    H.send_signal(getattr(w.Inputs, name), value, widget=w)
    wait(w)


# ------------------------------------------------------------------ widget builders (return widget, settings)
def file_settings(fn):
    return {"__version__": 1, "context_settings": [], "domain_editor": {}, "recent_paths": [RecentPath(abspath=fn, prefix="basedir", relpath=fn, title="")],
            "recent_urls": [], "sheet_names": {}, "source": 0, "url": "", "controlAreaVisible": True}


def preprocess(data, prep, cls=OWPreprocess, extra=None):
    stored = {"storedsettings": {"name": "", "preprocessors": prep}, "autocommit": True}
    stored.update(extra or {})
    w = H.create_widget(cls, stored_settings=stored)
    send(w, "data", data)
    w.commit.now()
    return w, pack(w)


def select_rows(data, value):
    w = H.create_widget(OWSelectRows)
    send(w, "data", data)
    w.remove_all()
    var = data.domain["split"]
    w.add_row(var, 0, [var.values.index(value) + 1])   # combo is ("",) + values, so 1-based
    w.conditions_changed()
    w.commit.now()
    return w, pack(w)


def learner(cls, data, **stored):
    w = H.create_widget(cls, stored_settings=stored or None)
    send(w, "data", data)
    w.apply()
    return w, pack(w)


def test_and_score(train, lrn, test=None, by_feature=False):
    w = H.create_widget(OWTestAndScore)
    send(w, "train_data", train)
    if test is not None:
        send(w, "test_data", test)
    H.send_signal(w.Inputs.learner, lrn, 0, widget=w)
    if by_feature:
        w.resampling = OWTestAndScore.FeatureFold
        w.fold_feature = train.domain["sample_id"]
        w.fold_feature_selected = True
    else:
        w.resampling = OWTestAndScore.TestOnTest
    w._param_changed()
    wait(w)
    return w, pack(w)


def rmse_of(w):
    res = out(w, "evaluations_results")
    return float(Orange.evaluation.RMSE(res)[0]), res


def scatter(pred, ycol):
    w = H.create_widget(OWScatterPlot)
    send(w, "data", pred)
    dom = pred.domain
    w.attr_x = dom.class_var
    w.attr_y = dom[ycol]
    w.attr_label = dom["sample_id"]
    w.attr_color = dom.class_var
    w.graph.show_reg_line = True
    w.attr_changed()
    return w, pack(w)


def predictions(data, model):
    w = H.create_widget(OWPredictions)
    send(w, "data", data)
    H.send_signal(w.Inputs.predictors, model, 0, widget=w)
    wait(w)
    return w, pack(w)


def spectra(data):
    w = H.create_widget(OWSpectra)
    send(w, "data", data)
    return w, pack(w)


# ------------------------------------------------------------------ build the three flows
NODES, LINKS, NOTES = [], [], []


def node(cls, title, pos, settings):
    NODES.append(dict(cls=cls, title=title, pos=pos, settings=settings))
    return len(NODES) - 1


def link(src, out_name, dst, in_name):
    LINKS.append((src, out_name, dst, in_name))


def note(rect, text):
    NOTES.append((rect, text))


data = {k: Orange.data.Table(os.path.join(ORANGE_DIR, v)) for k, v in CSV.items()}
report = {}

# --- Raman: File -> SG -> Integrate -> Feature Constructor -> Select Columns -> rows -> Linear Regression
y0 = 60
nR = node(OWFile, "File Raman 785 nm", (60, y0 + 120), file_settings(CSV["raman"]))
w, s = spectra(data["raman"]); node(OWSpectra, "Spectra 原始 Raman", (230, y0 - 10), s); nRspec = len(NODES) - 1
w_sg, s = preprocess(data["raman"], [("orangecontrib.spectroscopy.savitzkygolay", SG)]); nRsg = node(OWPreprocess, "Preprocess Spectra SG 平滑 7 點", (230, y0 + 120), s)
d_sg = out(w_sg, "preprocessed_data")
w_int, s = preprocess(d_sg, INTEGRALS, cls=OWIntegrate, extra={"output_metas": False}); nRint = node(OWIntegrate, "Integrate Spectra 880 與 981 cm-1", (400, y0 + 120), s)
d_int = out(w_int, "preprocessed_data")
INT_NAMES = [a.name for a in d_int.domain.attributes]
assert len(INT_NAMES) == 2 and INT_NAMES[0].startswith("862") and INT_NAMES[1].startswith("968"), INT_NAMES
RATIO = ContinuousDescriptor(name="ratio", expression=f"{sanitized_name(INT_NAMES[0])} / {sanitized_name(INT_NAMES[1])}", number_of_decimals=None, meta=False)
w_fc = H.create_widget(OWFeatureConstructor, stored_settings={"descriptors": [RATIO], "currentIndex": 0})
send(w_fc, "data", d_int); w_fc.apply() if hasattr(w_fc, "apply") else None
d_fc = out(w_fc, "data")
nRfc = node(OWFeatureConstructor, "Feature Constructor ratio = A880 ÷ A981", (570, y0 + 120), pack(w_fc))
w_col = H.create_widget(OWSelectAttributes)
send(w_col, "data", d_fc)
dom = d_fc.domain
w_col.used_attrs[:] = [dom["ratio"]]
w_col.class_attrs[:] = [dom.class_var]
w_col.meta_attrs[:] = [dom[n] for n in INT_NAMES] + list(dom.metas)
w_col.available_attrs[:] = []
w_col.commit.now()
d_col = out(w_col, "data")
assert [a.name for a in d_col.domain.attributes] == ["ratio"], d_col.domain.attributes
w_col.update_domain_role_hints()
nRcol = node(OWSelectAttributes, "Select Columns 只用 ratio", (740, y0 + 120), pack(w_col))
rows = {}
for i, (val, title) in enumerate((("calibration", "Select Rows 校正集"), ("test", "Select Rows 測試集"), ("domain", "Select Rows 梅酒（範圍外）"))):
    w, s = select_rows(d_col, val)
    rows[val] = out(w, "matching_data")
    node(OWSelectRows, title, (910, y0 + 20 + 100 * i), s)
nRcal, nRtst, nRdom = len(NODES) - 3, len(NODES) - 2, len(NODES) - 1
assert (len(rows["calibration"]), len(rows["test"]), len(rows["domain"])) == (39, 24, 3)
w_lr, s = learner(OWLinearRegression, rows["calibration"]); nRlr = node(OWLinearRegression, "Linear Regression", (1080, y0 - 70), s)
lr_learner, lr_model = out(w_lr, "learner"), out(w_lr, "model")
w_ts, s = test_and_score(rows["calibration"], lr_learner, rows["test"]); nRts = node(OWTestAndScore, "Test and Score 測試集 RMSEP", (1250, y0 + 120), s)
report["Raman ratio RMSEP"] = rmse_of(w_ts)[0]
pred = out(w_ts, "predictions")
w, s = scatter(pred, "Linear Regression"); nRsp = node(OWScatterPlot, "Scatter Plot 標示 vs 預測", (1420, y0 + 120), s)
w, s = predictions(rows["domain"], lr_model); nRpred = node(OWPredictions, "Predictions 梅酒", (1250, y0 + 220), s)
for a, o, b, i in ((nR, "data", nRspec, "data"), (nR, "data", nRsg, "data"), (nRsg, "preprocessed_data", nRint, "data"),
                   (nRint, "preprocessed_data", nRfc, "data"), (nRfc, "data", nRcol, "data"),
                   (nRcol, "data", nRcal, "data"), (nRcol, "data", nRtst, "data"), (nRcol, "data", nRdom, "data"),
                   (nRcal, "matching_data", nRlr, "data"), (nRcal, "matching_data", nRts, "train_data"),
                   (nRtst, "matching_data", nRts, "test_data"), (nRlr, "learner", nRts, "learner"),
                   (nRts, "predictions", nRsp, "data"), (nRdom, "matching_data", nRpred, "data"), (nRlr, "model", nRpred, "predictors")):
    link(a, o, b, i)
note((20, y0 - 150, 560, 110), "① Raman 785 nm（內標法）：SG 平滑 7 點 → Integrate Spectra 以端點連線扣基線，積分乙醇 862–902 cm-1 與 Na2SO4 內標 968–994 cm-1 → Feature Constructor 算 ratio = A880 ÷ A981 → Select Columns 只留 ratio 當特徵。")
note((1080, y0 - 150, 520, 110), "② Linear Regression 只用 ratio 一個變數（＝一條校正線）。Test and Score 用「Test on test data」：上排校正集訓練、測試集評分，RMSE 就是 RMSEP。梅酒（split = domain）不在測試集，接到 Predictions 看它被估成多少。")

# --- NIR-A and NIR-B: (Cut) -> rows -> PLS -> two Test and Score
def nir_row(key, y, title, cut):
    d = data[key]
    nF = node(OWFile, f"File {title}", (60, y + 100), file_settings(CSV[key]))
    src, src_out, x0 = nF, "data", 230
    if cut:
        w, s = preprocess(d, [("orangecontrib.spectroscopy.cut", CUT)])
        d = out(w, "preprocessed_data")
        assert not any(1870 <= float(a.name) <= 2010 for a in d.domain.attributes)
        nCut = node(OWPreprocess, "Preprocess Spectra 去除 1870–2010 nm", (230, y + 100), s)
        link(nF, "data", nCut, "data")
        src, src_out, x0 = nCut, "preprocessed_data", 400
    w, s = spectra(d); nSp = node(OWSpectra, f"Spectra {title}", (x0, y - 20), s); link(src, src_out, nSp, "data")
    rws, ids = {}, {}
    for i, (val, t) in enumerate((("calibration", "Select Rows 校正集"), ("test", "Select Rows 測試集"), ("domain", "Select Rows 梅酒（範圍外）"))):
        w, s = select_rows(d, val)
        rws[val] = out(w, "matching_data")
        ids[val] = node(OWSelectRows, t, (x0, y + 80 + 100 * i), s)
        link(src, src_out, ids[val], "data")
    w_pls, s = learner(OWPLS, rws["calibration"], n_components=LV[key], scale=True)
    nP = node(OWPLS, f"PLS（{LV[key]} LV）", (x0 + 170, y - 40), s)
    link(ids["calibration"], "matching_data", nP, "data")
    lrn, mdl = out(w_pls, "learner"), out(w_pls, "model")
    w_cv, s = test_and_score(rws["calibration"], lrn, by_feature=True)
    nCV = node(OWTestAndScore, "Test and Score 交叉驗證 RMSECV", (x0 + 340, y), s)
    report[f"{key} RMSECV"] = rmse_of(w_cv)[0]
    w_ts, s = test_and_score(rws["calibration"], lrn, rws["test"])
    nTS = node(OWTestAndScore, "Test and Score 測試集 RMSEP", (x0 + 340, y + 120), s)
    report[f"{key} RMSEP"] = rmse_of(w_ts)[0]
    w, s = scatter(out(w_ts, "predictions"), "PLS")
    nSc = node(OWScatterPlot, "Scatter Plot 標示 vs 預測", (x0 + 510, y + 120), s)
    w, s = predictions(rws["domain"], mdl)
    nPr = node(OWPredictions, "Predictions 梅酒", (x0 + 340, y + 240), s)
    for a, o, b, i in ((ids["calibration"], "matching_data", nCV, "train_data"), (nP, "learner", nCV, "learner"),
                       (ids["calibration"], "matching_data", nTS, "train_data"), (ids["test"], "matching_data", nTS, "test_data"),
                       (nP, "learner", nTS, "learner"), (nTS, "predictions", nSc, "data"),
                       (ids["domain"], "matching_data", nPr, "data"), (nP, "model", nPr, "predictors")):
        link(a, o, b, i)


nir_row("nirA", 560, "NIR-A 900–1700 nm", cut=False)
note((20, 420, 600, 90), f"③ NIR-A 900–1700 nm：不做前處理（這次 SNV 反而變差），PLS {LV['nirA']} 個 LV。上面的 Test and Score 用「Cross validation by feature → sample_id」（同一支的 3 次量測一起拿走）→ RMSECV；下面用測試集 → RMSEP。")
nir_row("nirB", 1060, "NIR-B 1350–2150 nm", cut=True)
note((20, 920, 640, 90), f"④ NIR-B 1350–2150 nm：先用 Preprocess Spectra 的 Cut（Remove）去掉 1940 nm 水的飽和帶（1870–2010 nm），PLS {LV['nirB']} 個 LV。練習：把 Components 改成 1–10，看上面的 RMSE 何時最小；加 SNV 看看是否變差。")

# ------------------------------------------------------------------ write .ows (same layout as OR13)
def encode(settings):
    try:
        if ast.literal_eval(repr(settings)) == settings:
            return "literal", repr(settings)
    except (ValueError, SyntaxError):
        pass
    return "pickle", base64.encodebytes(pickle.dumps(settings, protocol=4)).decode("ascii")


def channel(cls, kind, attr):
    return getattr(getattr(cls, kind), attr)


lines = ["<?xml version='1.0' encoding='utf-8'?>",
         '<scheme version="2.0" title="WX 乙醇定量：NIR × Raman" description="Raman：SG 平滑 → 扣基線積分 → ratio 內標校正線；NIR-A／NIR-B：PLS，以樣品分組交叉驗證得 RMSECV、測試集得 RMSEP；梅酒做適用範圍檢查。">',
         "\t<nodes>"]
for i, n in enumerate(NODES):
    c = n["cls"]
    lines.append(f'\t\t<node id="{i}" name={quoteattr(c.name)} qualified_name="{c.__module__}.{c.__name__}" project_name="{project(c)}" version="" title={quoteattr(n["title"])} position="{n["pos"]}" />')
lines += ["\t</nodes>", "\t<links>"]
for i, (a, o, b, inp) in enumerate(LINKS):
    so, si = channel(NODES[a]["cls"], "Outputs", o), channel(NODES[b]["cls"], "Inputs", inp)
    lines.append(f'\t\t<link id="{i}" source_node_id="{a}" sink_node_id="{b}" source_channel={quoteattr(so.name)} sink_channel={quoteattr(si.name)} enabled="true" source_channel_id="{so.id}" sink_channel_id="{si.id}" />')
lines += ["\t</links>", "\t<annotations>"]
for i, (rect, text) in enumerate(NOTES):
    r = tuple(float(v) for v in rect)
    lines.append(f'\t\t<text id="{i}" type="text/plain" rect="{r}" font-family="Microsoft JhengHei" font-size="13">{escape(text)}</text>')
lines += ["\t</annotations>", "\t<thumbnail />", "\t<node_properties>"]
for i, n in enumerate(NODES):
    fmt, txt = encode(n["settings"])
    lines.append(f'\t\t<properties node_id="{i}" format="{fmt}">{escape(txt)}</properties>')
lines += ["\t</node_properties>", "\t<session_state>", "\t\t<window_groups />", "\t</session_state>", "</scheme>", ""]
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))
print(f"wrote {OUT}: {len(NODES)} widgets, {len(LINKS)} links, {len(NOTES)} notes")
for k, v in report.items():
    print(f"  build   {k:18s} {v:.3f}")

# ------------------------------------------------------------------ verify: parse the file and re-run from saved settings
from orangecanvas.scheme.readwrite import parse_ows_stream, loads

with open(OUT, "rb") as fh:
    sch = parse_ows_stream(fh)
props = {int(n.id): loads(n.data.data, n.data.format) for n in sch.nodes}
assert len(sch.nodes) == len(NODES) and len(sch.links) == len(LINKS)
qual = {int(n.id): n.qualified_name for n in sch.nodes}
widgets, outputs = {}, {}
order = sorted(range(len(NODES)), key=lambda k: (NODES[k]["pos"][1] // 380, NODES[k]["pos"][0]))   # left-to-right per row
pending = list(range(len(NODES)))
incoming = {k: [l for l in sch.links if int(l.sink_node_id) == k] for k in range(len(NODES))}
done = set()
while pending:
    progress = False
    for k in list(pending):
        if any(int(l.source_node_id) not in done for l in incoming[k]):
            continue
        cls = NODES[k]["cls"]
        st = dict(props[k])
        if cls is OWFile:
            outputs[(k, "data")] = Orange.data.Table(os.path.join(ORANGE_DIR, st["recent_paths"][0].relpath))
            done.add(k); pending.remove(k); progress = True
            continue
        w = H.create_widget(cls, stored_settings=st)
        for l in incoming[k]:
            val = outputs[(int(l.source_node_id), l.source_channel_id)]
            inp = next(i for i in (getattr(cls.Inputs, n) for n in dir(cls.Inputs)) if getattr(i, "id", None) == l.sink_channel_id)
            if inp.id in ("learner", "predictors"):   # multi-input channels need a link id
                H.send_signal(inp, val, 0, widget=w)
            else:
                H.send_signal(inp, val, widget=w)
        wait(w)
        if hasattr(w, "commit") and hasattr(w.commit, "now"):
            w.commit.now()
        if hasattr(w, "apply") and cls in (OWPLS, OWLinearRegression, OWFeatureConstructor):
            w.apply()
        wait(w)
        for o in (getattr(cls.Outputs, n) for n in dir(cls.Outputs)):
            if hasattr(o, "id") and hasattr(o, "type"):
                outputs[(k, o.id)] = H.get_output(o, widget=w)
        widgets[k] = w
        done.add(k); pending.remove(k); progress = True
    assert progress, "cycle or missing input"

print("verify (re-created from the saved .ows):")
for k, w in widgets.items():
    if NODES[k]["cls"] is OWTestAndScore:
        res = H.get_output(w.Outputs.evaluations_results, widget=w)
        mode = "RMSECV" if w.resampling == OWTestAndScore.FeatureFold else "RMSEP"
        fold = getattr(w.fold_feature, "name", None) if w.resampling == OWTestAndScore.FeatureFold else "-"
        print(f"  node {k:2d} {NODES[k]['title']:28s} {mode}: {float(Orange.evaluation.RMSE(res)[0]):.3f}  (n={len(res.actual)}, fold by {fold})")
    if NODES[k]["cls"] is OWPredictions:
        p = H.get_output(w.Outputs.annotated, widget=w)
        col = [m for m in p.domain.metas if m.name in ("PLS", "Linear Regression")][0]
        print(f"  node {k:2d} {NODES[k]['title']:28s} plum wine mean prediction {np.nanmean(p.get_column(col)):.2f} (label 12)")

# ------------------------------------------------------------------ flow image for tools.html (1400 px wide, like orange/img/OR13_*.png)
from AnyQt.QtWidgets import QApplication
from AnyQt.QtGui import QImage, QPainter, QColor, QFont, QFontDatabase
from AnyQt.QtCore import QRectF, Qt
from orangecanvas.registry import WidgetRegistry
from orangewidget.workflow.discovery import WidgetDiscovery
from Orange.canvas.config import Config
from orangecanvas.scheme import readwrite, Scheme
from orangecanvas.canvas.scene import CanvasScene

QFontDatabase.addApplicationFont("C:/Windows/Fonts/msjh.ttc")      # same look as the OR*.png images
QApplication.instance().setFont(QFont("Microsoft JhengHei", 9))
reg = WidgetRegistry()
WidgetDiscovery(reg).run(Config.widgets_entry_points())
sch2 = Scheme()
with open(OUT, "rb") as fh:
    readwrite.scheme_load(sch2, fh, registry=reg)
scene = CanvasScene()
scene.set_registry(reg)
scene.set_scheme(sch2)
QApplication.processEvents()
scene.clearSelection()
rect = scene.itemsBoundingRect().adjusted(-20, -20, 20, 20)
width = 1400
img = QImage(width, int(rect.height() * width / rect.width()), QImage.Format_ARGB32)
img.fill(QColor("white"))
painter = QPainter(img)
painter.setRenderHint(QPainter.Antialiasing)
painter.setRenderHint(QPainter.TextAntialiasing)
scene.render(painter, QRectF(img.rect()), rect, Qt.KeepAspectRatio)
painter.end()
png = os.path.join(ORANGE_DIR, "img", "ORX_ethanol_nir_raman.png")
img.save(png)
print(f"wrote {png}: {img.width()}x{img.height()}")
