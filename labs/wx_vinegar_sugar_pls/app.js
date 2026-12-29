/* 醋＋糖 NIR → PLS 醋酸定量：第 2 週分析工具 */
(function () {
  const M = PLSMath;
  const $ = id => document.getElementById(id);
  const S = { spec: null, ref: null, data: null, predCount: 0, preds: null, truthLoaded: false };
  const SUGAR_LEVELS = [0, 5, 10, 20];
  const SEQ = ['var(--seq-1)', 'var(--seq-2)', 'var(--seq-3)', 'var(--seq-4)'];
  const COL = { A: 'var(--series-1)', B: 'var(--series-2)' };

  // ───────── CSV ─────────
  function parseCSV(text) {
    text = text.replace(/^﻿/, '');
    const rows = [];
    let row = [], cell = '', q = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) {
        if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch;
      } else if (ch === '"') q = true;
      else if (ch === ',') { row.push(cell); cell = ''; }
      else if (ch === '\n' || ch === '\r') {
        if (ch === '\r' && text[i + 1] === '\n') i++;
        row.push(cell); cell = '';
        if (row.some(c => c.trim() !== '')) rows.push(row);
        row = [];
      } else cell += ch;
    }
    row.push(cell);
    if (row.some(c => c.trim() !== '')) rows.push(row);
    return rows;
  }
  const num = v => { const x = parseFloat(String(v).trim()); return isFinite(x) ? x : null; };
  // 瓶號一律轉大寫，檔名打 c05_1 或 C05_1 都對得上主表
  const bottleOf = name => String(name).trim().replace(/_(\d+)(_.*)?$/, '').toUpperCase();

  function readSpectra(text) {
    const rows = parseCSV(text);
    const wl = rows[0].slice(1).map(num);
    if (wl.some(v => v === null)) throw new Error('光譜檔第一列（除了第一欄）應該都是波長數字。');
    const out = [];
    rows.slice(1).forEach(r => {
      const name = String(r[0]).trim();
      if (!name || /^W\d+/i.test(name)) return;
      const x = r.slice(1, wl.length + 1).map(num);
      if (x.length !== wl.length || x.some(v => v === null)) throw new Error('樣品 ' + name + ' 的光譜有空格或非數字。');
      out.push({ name, bottle: bottleOf(name), x });
    });
    return { wl, rows: out };
  }

  // InnoSpectra（NIR-M-T1 等）每掃一次存一個 CSV：前面是設定資訊，「***Scan Data***」之後才是 波長, 吸光度, 參考, 樣品
  const isInno = text => text.indexOf('***Scan Data***') >= 0;
  function readInnoOne(text) {
    const rows = parseCSV(text);
    const k = rows.findIndex(r => /^Wavelength/i.test(String(r[0]).trim()));
    if (k < 0) throw new Error('找不到「Wavelength (nm)」這一列。');
    const ia = rows[k].findIndex(c => /^Absorbance/i.test(String(c).trim()));
    if (ia < 0) throw new Error('找不到「Absorbance (AU)」欄。');
    const wl = [], x = [];
    rows.slice(k + 1).forEach(r => { const w = num(r[0]), a = num(r[ia]); if (w !== null && a !== null) { wl.push(w); x.push(a); } });
    if (wl.length < 10) throw new Error('光譜點數太少。');
    const dt = rows.find(r => /^Data Date-Time/i.test(String(r[0]).trim()));
    return { wl, x, time: dt ? String(dt[1]).trim() : '' };
  }
  function interp(wl0, wl, x) {
    let j = 0;
    return wl0.map(w => {
      while (j < wl.length - 2 && wl[j + 1] < w) j++;
      const t = (w - wl[j]) / (wl[j + 1] - wl[j]);
      return x[j] + t * (x[j + 1] - x[j]);
    });
  }
  // files: [{name: 檔名, text}]；樣品名＝檔名在「_Column」之前的部分（例 C05_1_Column 1_20261222_101500.csv → C05_1）
  function readInnoFiles(files) {
    const scans = files.map(f => {
      let s;
      try { s = readInnoOne(f.text); } catch (e) { throw new Error(f.name + '：' + e.message); }
      const base = f.name.replace(/\.csv$/i, '');
      const m = base.match(/^(.*?)_Column\b.*?(\d{8}_\d{6})?(?:_[a-z])?$/i);
      s.sample = (m ? m[1] : base).trim();
      s.stamp = (m && m[2]) || s.time || f.name;
      s.file = f.name;
      return s;
    }).sort((p, q) => p.stamp < q.stamp ? -1 : p.stamp > q.stamp ? 1 : 0);
    const wl0 = scans[0].wl.map(w => Math.round(w * 100) / 100);
    let regrid = 0;
    const count = {}, total = {};
    scans.forEach(s => { total[s.sample] = (total[s.sample] || 0) + 1; });
    const out = [];
    scans.forEach(s => {
      const same = s.wl.length === wl0.length && s.wl.every((w, j) => Math.abs(w - wl0[j]) < 0.02);
      const x = same ? s.x : (regrid++, interp(wl0, s.wl, s.x));
      // 檔名本身已是 代號_次數（C05_1）就照用；同名掃很多次（mulberry_1221 那種）就依時間補上 _1、_2…
      let name = s.sample;
      if (!/_\d+$/.test(name) || total[name] > 1) { count[name] = (count[name] || 0) + 1; if (!/_\d+$/.test(name)) name = name + '_' + count[name]; }
      if (/^W\d+/i.test(name)) return;
      out.push({ name, bottle: bottleOf(name), x });
    });
    if (!out.length) throw new Error('沒有可用的樣品光譜（W 開頭的對照水不算）。');
    return { wl: wl0, rows: out, inno: { files: scans.length, regrid } };
  }
  function wideCSV(spec) {
    return ['sample,' + spec.wl.join(',')].concat(spec.rows.map(r => r.name + ',' + r.x.join(','))).join('\n') + '\n';
  }

  function readReference(text) {
    const rows = parseCSV(text);
    const h = rows[0].map(c => c.trim().toLowerCase());
    const col = k => h.indexOf(k.toLowerCase());
    const need = ['sample', 'set', 'acid_g100mL'];
    need.forEach(k => { if (col(k) < 0) throw new Error('主表缺少欄位：' + k); });
    const map = {};
    rows.slice(1).forEach(r => {
      const g = k => (col(k) >= 0 ? String(r[col(k)] || '').trim() : '');
      const s = g('sample').toUpperCase();
      if (!s) return;
      map[s] = { sample: s, set: g('set').toLowerCase(), group: g('group'), category: g('category'), sugarType: g('sugar_type'),
        acid: num(g('acid_g100mL')), sugar: num(g('sugar_g100mL')), pal: g('PAL') };
    });
    return map;
  }

  function join() {
    const { wl, rows } = S.spec, ref = S.ref;
    const used = rows.filter(r => ref[r.bottle]);
    const noRef = [...new Set(rows.filter(r => !ref[r.bottle]).map(r => r.bottle))];
    const noSpec = Object.keys(ref).filter(k => !rows.some(r => r.bottle === k));
    S.data = { wl, X: used.map(r => r.x), meta: used.map(r => Object.assign({ name: r.name, bottle: r.bottle }, ref[r.bottle])) };
    const cal = S.data.meta.filter(m => m.set === 'cal'), test = S.data.meta.filter(m => m.set === 'test');
    const nb = a => new Set(a.map(m => m.bottle)).size;
    let msg = (S.demo ? '【模擬數據，只供練習】' : '') + `讀到 ${used.length} 條光譜：校正集 ${nb(cal)} 瓶、測試集 ${nb(test)} 瓶，波長 ${wl[0]}～${wl[wl.length - 1]} nm（${wl.length} 點）。`;
    let warn = '';
    if (noRef.length) warn += `\n光譜裡有、主表沒有的樣品（不會用到）：${noRef.join('、')}`;
    if (noSpec.length) warn += `\n主表裡有、光譜沒有的樣品：${noSpec.join('、')}`;
    const badCal = cal.filter(m => m.acid === null);
    if (badCal.length) warn += `\n校正瓶缺醋酸值：${[...new Set(badCal.map(m => m.bottle))].join('、')}`;
    S.truthLoaded = test.length > 0 && test.every(m => m.acid !== null);
    $('loadMsg').innerHTML = `<div class="msg ok">${esc(msg)}</div>` + (warn ? `<div class="msg warn">${esc(warn.trim())}</div>` : '');
    if (nb(cal.filter(m => m.sugar === 0)) < 3) throw new Error('糖 0 的校正瓶少於 3 瓶，建不了模型 A。');
    $('wlMin').value = Math.ceil(wl[0]); $('wlMax').value = Math.floor(wl[wl.length - 1]); $('exMin').value = ''; $('exMax').value = '';
    S.predCount = 0; S.preds = null;
    ['s2', 's3', 's4', 's5'].forEach(id => $(id).classList.remove('locked'));
    $('q1').hidden = false;
    $('predTable').innerHTML = ''; $('cPred').innerHTML = ''; $('predCount').textContent = ''; $('btnExport').disabled = true;
    drawRaw();
    recompute();
  }

  // ───────── 前處理 ─────────
  function prepared() {
    const mode = $('selPrep').value, d = S.data;
    const lo = num($('wlMin').value), hi = num($('wlMax').value);
    const ex = exclusion();
    const keep = d.wl.map((w, j) => (lo === null || w >= lo) && (hi === null || w <= hi) && !(ex && w >= ex[0] && w <= ex[1]) ? j : -1).filter(j => j >= 0);
    if (keep.length < 10) throw new Error('波長範圍太窄（少於 10 點）。');
    // 只用留下來的波長做前處理：排除的波段（例如水吸收飽和的 1900–2000 nm）不會影響 SNV，導數也不會跨過缺口
    const segs = [];
    keep.forEach((j, k) => { if (k && j === keep[k - 1] + 1) segs[segs.length - 1].push(k); else segs.push([k]); });
    if (segs.some(g => g.length < 10)) throw new Error('排除波段之後，有一段波長少於 10 點。請調整範圍。');
    let X = d.X.map(r => keep.map(j => r[j]));
    if (mode === 'SNV' || mode === 'SNV+SG') X = M.prep(X, 'SNV');
    if (mode === 'SG' || mode === 'SNV+SG') {
      const parts = segs.map(g => M.prep(X.map(r => g.map(k => r[k])), 'SG'));
      X = X.map((_, i) => [].concat(...parts.map(p => p[i])));
    }
    return { X, wl: keep.map(j => d.wl[j]) };
  }
  // 排除波段：兩格都有填才算
  function exclusion() {
    const a = num($('exMin').value), b = num($('exMax').value);
    if (a === null || b === null) return null;
    if (a >= b) throw new Error('排除波段的起點要小於終點。');
    return [a, b];
  }

  function idx(pred) { return S.data.meta.map((m, i) => (pred(m) ? i : -1)).filter(i => i >= 0); }
  const take = (arr, ii) => ii.map(i => arr[i]);
  function byBottle(ii, vals) {
    const g = {};
    ii.forEach((i, k) => { const b = S.data.meta[i].bottle; (g[b] = g[b] || []).push(vals[k]); });
    return Object.keys(g).sort().map(b => {
      const v = g[b], m = M.mean(v);
      return { bottle: b, mean: m, sd: v.length > 1 ? M.sd(v) : 0, n: v.length, meta: S.data.meta[ii[0] === undefined ? 0 : ii.find(i => S.data.meta[i].bottle === b)] };
    });
  }

  // ───────── 主要計算 ─────────
  function recompute() {
    if (!S.data) return;
    try {
      $('loadMsg').querySelectorAll('.prepErr').forEach(n => n.remove());
      const P = prepared();
      S.P = P;
      drawPrep(P);
      const iA = idx(m => m.set === 'cal' && m.sugar === 0 && m.acid !== null);
      const iB = idx(m => m.set === 'cal' && m.acid !== null);
      const grp = i => S.data.meta[i].group || S.data.meta[i].bottle;
      const nbA = new Set(iA.map(i => S.data.meta[i].bottle)).size;
      const maxA = Math.max(1, Math.min(4, nbA - 2)), maxB = Math.min(6, new Set(iB.map(i => S.data.meta[i].bottle)).size - 2);
      S.cv = {
        A: curve(take(P.X, iA), take(S.data.meta.map(m => m.acid), iA), iA.map(grp), maxA),
        B: curve(take(P.X, iB), take(S.data.meta.map(m => m.acid), iB), iB.map(grp), maxB)
      };
      S.iA = iA; S.iB = iB;
      fillLV('lvA', S.cv.A); fillLV('lvB', S.cv.B);
      drawCV();
      afterLV();
    } catch (e) {
      $('loadMsg').querySelectorAll('.prepErr').forEach(n => n.remove());
      $('loadMsg').innerHTML += `<div class="msg warn prepErr">${esc(e.message)}</div>`;
    }
  }

  function curve(X, y, g, maxLV) {
    const out = [];
    for (let lv = 1; lv <= maxLV; lv++) {
      const m = M.fit(X, y, lv, true);
      const cv = M.cv(X, y, g, lv, true, false);
      out.push({ lv, rmsec: M.metrics(y, M.predict(m, X)).rmse, rmsecv: cv.metrics.rmse, pred: cv.pred });
    }
    return out;
  }

  function fillLV(id, cur) {
    const sel = $(id), prev = Number(sel.value);
    const best = cur.reduce((b, c) => (c.rmsecv < b.rmsecv ? c : b)).lv;
    sel.innerHTML = cur.map(c => `<option value="${c.lv}">${c.lv}${c.lv === best ? '（RMSECV 最小）' : ''}</option>`).join('');
    sel.value = sel.dataset.touched && cur.some(c => c.lv === prev) ? prev : best;
  }

  function afterLV() {
    const lvA = Number($('lvA').value), lvB = Number($('lvB').value);
    const d = S.data, P = S.P, y = d.meta.map(m => m.acid);
    S.mA = M.fit(take(P.X, S.iA), take(y, S.iA), lvA, true);
    S.mB = M.fit(take(P.X, S.iB), take(y, S.iB), lvB, true);
    const a = S.cv.A[lvA - 1], b = S.cv.B[lvB - 1];
    $('cvTable').innerHTML = `<table><tr><th>模型</th><th>校正瓶數</th><th>LV</th><th>RMSEC</th><th>RMSECV（分組）</th></tr>
      <tr><td>A 只用無糖</td><td>${nb(S.iA)}</td><td>${lvA}</td><td>${f3(a.rmsec)}</td><td>${f3(a.rmsecv)}</td></tr>
      <tr><td>B 含糖</td><td>${nb(S.iB)}</td><td>${lvB}</td><td>${f3(b.rmsec)}</td><td>${f3(b.rmsecv)}</td></tr></table>
      <p class="small">單位都是 g/100 mL 醋酸。RMSEC 是模型預測自己的校正瓶，一定偏樂觀；RMSECV 才接近對新樣品的誤差。</p>`;
    drawLeak();
    drawSugar();
    if (S.preds) $('predCount').textContent = `LV 或前處理改了：目前的預測是用舊設定算的，要再按一次才會更新（會再記一次）。`;
  }
  const nb = ii => new Set(ii.map(i => S.data.meta[i].bottle)).size;

  function drawLeak() {
    if (!$('chkLeak').checked) { $('leakMsg').innerHTML = ''; return; }
    const lvB = Number($('lvB').value), P = S.P, y = S.data.meta.map(m => m.acid);
    const X = take(P.X, S.iB), yy = take(y, S.iB);
    // 依瓶排序後逐筆分折：同一瓶的 3 次掃描會分到不同折
    const order = S.iB.map((_, k) => k).sort((p, q) => S.data.meta[S.iB[p]].name < S.data.meta[S.iB[q]].name ? -1 : 1);
    const Xo = order.map(k => X[k]), yo = order.map(k => yy[k]);
    const leak = M.cv(Xo, yo, yo.map(() => 0), lvB, true, true).metrics.rmse;
    const honest = S.cv.B[lvB - 1].rmsecv;
    $('leakMsg').innerHTML = `<div class="msg warn">模型 B（${lvB} LV）：分組 RMSECV = ${f3(honest)}；逐筆隨機分折 RMSECV = ${f3(leak)}。` +
      `\n逐筆分折時，驗證的那一筆，它的「兄弟掃描」還在訓練集裡，模型等於看過答案，所以誤差${leak < honest ? '變小、看起來比較準' : '沒有變小（這次剛好），但方法仍然是錯的'}。報告一定要用分組的數字。</div>`;
  }

  function drawSugar() {
    const d = S.data, P = S.P;
    const iOther = idx(m => m.set === 'cal' && m.acid !== null && m.sugar !== null && m.sugar > 0);
    const pA = M.predict(S.mA, take(P.X, iOther));
    const bA = byBottle(iOther, pA.map((p, k) => p - d.meta[iOther[k]].acid));
    const lvB = Number($('lvB').value), cvB = S.cv.B[lvB - 1].pred;
    const iBs = S.iB.map((i, k) => ({ i, k })).filter(o => d.meta[o.i].sugar !== null);
    const bB = byBottle(iBs.map(o => o.i), iBs.map(o => cvB[o.k] - d.meta[o.i].acid));
    const pts = arr => arr.map(o => ({ x: o.meta.sugar, y: o.mean, label: `${o.bottle}：糖 ${o.meta.sugar}，醋酸 ${o.meta.acid}，誤差 ${sgn(o.mean)}` }));
    const sA = slope(bA.map(o => o.meta.sugar), bA.map(o => o.mean)), sB = slope(bB.map(o => o.meta.sugar), bB.map(o => o.mean));
    chart($('cSugar'), {
      title: '預測誤差 vs 糖濃度（每點一瓶，3 次掃描平均）', xlab: '蔗糖 (g/100 mL)', ylab: '預測 − 真值（g/100 mL 醋酸）', zero: true,
      series: [{ name: '模型 A 預測其他含糖校正瓶', color: COL.A, points: pts(bA), fit: sA },
               { name: '模型 B 分組交叉驗證', color: COL.B, points: pts(bB), fit: sB }]
    });
    $('sugarMsg').innerHTML = `<table><tr><th>模型</th><th>斜率（每 1 g/100 mL 糖，誤差變化）</th><th>20 g 糖時約差</th></tr>
      <tr><td>A</td><td>${sgn(sA.b)}</td><td>${sgn(sA.b * 20)}</td></tr><tr><td>B</td><td>${sgn(sB.b)}</td><td>${sgn(sB.b * 20)}</td></tr></table>`;
  }

  function predictTest() {
    const d = S.data, P = S.P;
    const iT = idx(m => m.set === 'test');
    if (!iT.length) { $('predTable').innerHTML = '<div class="msg warn">主表裡沒有測試集（set＝test）。</div>'; return; }
    S.predCount++;
    const XT = take(P.X, iT);
    const A = byBottle(iT, M.predict(S.mA, XT)), B = byBottle(iT, M.predict(S.mB, XT));
    S.preds = { A, B, settings: settings(), at: new Date() };
    $('predCount').textContent = `已預測 ${S.predCount} 次（${S.preds.at.toLocaleTimeString()}）`;
    $('btnExport').disabled = false;
    renderPreds();
  }

  function renderPreds() {
    if (!S.preds) return;
    const { A, B } = S.preds;
    const truth = b => S.ref[b] && S.ref[b].acid !== null ? S.ref[b] : null;
    const anyTruth = A.some(o => truth(o.bottle));
    let h = `<table><tr><th>測試瓶</th><th>PAL 讀值</th><th>模型 A 預測</th><th>模型 B 預測</th><th>B 的 3 次 SD</th>` +
      (anyTruth ? `<th>類別</th><th>糖</th><th>真值</th><th>A 誤差</th><th>B 誤差</th>` : '') + '</tr>';
    A.forEach((a, k) => {
      const b = B[k], t = truth(a.bottle), r = S.ref[a.bottle] || {};
      h += `<tr><td>${esc(a.bottle)}</td><td>${esc(r.pal || '')}</td><td>${f2(a.mean)}</td><td>${f2(b.mean)}</td><td>${f2(b.sd)}</td>`;
      if (anyTruth) {
        const eA = t ? a.mean - t.acid : null, eB = t ? b.mean - t.acid : null;
        h += `<td>${esc(t ? (t.category || '') + (t.sugarType ? '｜' + t.sugarType : '') : '')}</td><td>${t && t.sugar !== null ? t.sugar : ''}</td>` +
          `<td>${t ? t.acid : ''}</td><td class="${eA !== null && Math.abs(eA) > 1 ? 'bad' : ''}">${eA === null ? '' : sgn(eA)}</td>` +
          `<td class="${eB !== null && Math.abs(eB) > 1 ? 'bad' : ''}">${eB === null ? '' : sgn(eB)}</td>`;
      }
      h += '</tr>';
    });
    h += '</table>';
    if (anyTruth) {
      const rm = (arr, keep) => { const e = arr.filter(o => truth(o.bottle) && keep(truth(o.bottle))).map(o => o.mean - truth(o.bottle).acid); return e.length ? Math.sqrt(M.mean(e.map(v => v * v))) : null; };
      const cats = [['全部', () => true], ['網格內同糖種（off-grid）', t => t.category === 'off-grid'], ['換糖種', t => t.category === 'other-sugar'],
        ['外推', t => t.category === 'extrapolation'], ['市售', t => t.category === 'commercial']];
      h += '<table><tr><th>RMSEP</th>' + cats.map(c => `<th>${c[0]}</th>`).join('') + '</tr>' +
        ['A', 'B'].map(k => `<tr><td>模型 ${k}</td>` + cats.map(c => { const v = rm(S.preds[k], c[1]); return `<td>${v === null ? '—' : f2(v)}</td>`; }).join('') + '</tr>').join('') + '</table>';
      const pts = arr => arr.filter(o => truth(o.bottle)).map(o => ({ x: truth(o.bottle).acid, y: o.mean, label: `${o.bottle}：真值 ${truth(o.bottle).acid}，預測 ${f2(o.mean)}` }));
      chart($('cPred'), { title: '測試集：預測 vs 真值', xlab: '真值（g/100 mL 醋酸）', ylab: '預測（g/100 mL 醋酸）', diag: true,
        series: [{ name: '模型 A', color: COL.A, points: pts(A) }, { name: '模型 B', color: COL.B, points: pts(B) }] });
    } else {
      h += '<div class="msg ok">測試集真值還沒公布。先把預測下載交給老師；公布後載入教師版主表，就會出現誤差和 RMSEP。</div>';
      $('cPred').innerHTML = '';
    }
    $('predTable').innerHTML = h;
  }

  function settings() {
    return { prep: $('selPrep').value, wlMin: $('wlMin').value, wlMax: $('wlMax').value, ex: exclusion(), lvA: $('lvA').value, lvB: $('lvB').value,
      rmsecvA: S.cv.A[$('lvA').value - 1].rmsecv, rmsecvB: S.cv.B[$('lvB').value - 1].rmsecv };
  }

  function exportCSV() {
    const p = S.preds, s = p.settings;
    const lines = [['# 前處理', s.prep], ['# 波長', s.wlMin + '-' + s.wlMax + (s.ex ? '（排除 ' + s.ex[0] + '-' + s.ex[1] + '）' : '')], ['# LV A', s.lvA], ['# LV B', s.lvB],
      ['# RMSECV A', f3(s.rmsecvA)], ['# RMSECV B', f3(s.rmsecvB)], ['# 預測次數', S.predCount], ['# 時間', p.at.toISOString()],
      ['sample', 'pred_A', 'pred_B', 'sd_B']];
    p.A.forEach((a, k) => lines.push([a.bottle, f3(a.mean), f3(p.B[k].mean), f3(p.B[k].sd)]));
    const blob = new Blob(['﻿' + lines.map(r => r.join(',')).join('\r\n')], { type: 'text/csv' });
    const url = URL.createObjectURL(blob), a = document.createElement('a');
    a.href = url; a.download = '測試集預測.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // ───────── 圖 ─────────
  function drawRaw() {
    const d = S.data;
    const series = spectraSeries(d.X, d.wl);
    chart($('cRaw'), { title: '原始光譜（校正瓶，3 次平均；顏色越深糖越多）', xlab: '波長 (nm)', ylab: '吸光度', series, lines: true });
  }
  function drawPrep(P) {
    chart($('cPrep'), { title: '前處理後的光譜（校正瓶）', xlab: '波長 (nm)', ylab: $('selPrep').value === 'none' ? '吸光度' : '前處理後', series: spectraSeries(P.X, P.wl), lines: true });
  }
  function spectraSeries(X, wl) {
    const d = S.data, ii = idx(m => m.set === 'cal');
    const groups = {};
    ii.forEach(i => { const m = d.meta[i]; (groups[m.bottle] = groups[m.bottle] || { m, rows: [] }).rows.push(X[i]); });
    return SUGAR_LEVELS.map((lv, k) => {
      const bs = Object.keys(groups).filter(b => groups[b].m.sugar === lv);
      return { name: `糖 ${lv}`, color: SEQ[k], curves: bs.map(b => ({
        label: `${b}（醋酸 ${groups[b].m.acid}，糖 ${lv}）`,
        pts: wl.map((w, j) => ({ x: w, y: M.mean(groups[b].rows.map(r => r[j])) })) })) };
    }).filter(s => s.curves.length);
  }
  function drawCV() {
    const mk = (cur, name, color) => chart(name === 'A' ? $('cCvA') : $('cCvB'), {
      title: `模型 ${name}：誤差 vs LV 數`, xlab: 'LV 數', ylab: 'RMSE（g/100 mL）', integerX: true,
      series: [{ name: 'RMSECV（分組交叉驗證）', color, points: cur.map(c => ({ x: c.lv, y: c.rmsecv, label: `LV ${c.lv}：RMSECV ${f3(c.rmsecv)}` })), line: true },
               { name: 'RMSEC（預測自己）', color, dash: true, points: cur.map(c => ({ x: c.lv, y: c.rmsec, label: `LV ${c.lv}：RMSEC ${f3(c.rmsec)}` })), line: true }]
    });
    mk(S.cv.A, 'A', COL.A); mk(S.cv.B, 'B', COL.B);
  }

  function chart(el, o) {
    const W = 640, H = 300, L = 64, R = 16, T = 12, B = 46;
    const all = [];
    o.series.forEach(s => (s.points || []).forEach(p => all.push(p)));
    o.series.forEach(s => (s.curves || []).forEach(c => c.pts.forEach(p => all.push(p))));
    if (!all.length) { el.innerHTML = ''; return; }
    let [x0, x1] = ext(all.map(p => p.x)), [y0, y1] = ext(all.map(p => p.y));
    if (o.zero) { y0 = Math.min(y0, 0); y1 = Math.max(y1, 0); }
    if (o.diag) { x0 = y0 = Math.min(x0, y0); x1 = y1 = Math.max(x1, y1); }
    if (!o.lines) { const px = (x1 - x0) * 0.06 || 1, py = (y1 - y0) * 0.08 || 1; x0 -= px; x1 += px; y0 -= py; y1 += py; }
    else { const py = (y1 - y0) * 0.04 || 1; y0 -= py; y1 += py; }
    const X = v => L + (v - x0) / (x1 - x0) * (W - L - R), Y = v => H - B - (v - y0) / (y1 - y0) * (H - T - B);
    let g = '';
    ticks(y0, y1, 5).forEach(t => { g += `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}" stroke="var(--grid)"/><text x="${L - 6}" y="${Y(t) + 4}" text-anchor="end" font-size="12" fill="var(--text-secondary)">${fmt(t)}</text>`; });
    (o.integerX ? range(Math.ceil(x0), Math.floor(x1)) : ticks(x0, x1, 6)).forEach(t => { g += `<text x="${X(t)}" y="${H - B + 18}" text-anchor="middle" font-size="12" fill="var(--text-secondary)">${fmt(t)}</text>`; });
    g += `<line x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}" stroke="var(--line)"/>`;
    if (o.zero) g += `<line x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--text-secondary)" stroke-dasharray="4 4"/>`;
    if (o.diag) g += `<line x1="${X(x0)}" y1="${Y(x0)}" x2="${X(x1)}" y2="${Y(x1)}" stroke="var(--text-secondary)" stroke-dasharray="4 4"/>`;
    g += `<text x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle" font-size="13" fill="var(--text-primary)">${esc(o.xlab)}</text>`;
    g += `<text transform="translate(16 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle" font-size="13" fill="var(--text-primary)">${esc(o.ylab)}</text>`;
    o.series.forEach(s => {
      (s.curves || []).forEach(c => {
        // 波長中間有缺口（排除波段）就斷開，不要用直線連過去
        const dx = c.pts.length > 1 ? Math.abs(c.pts[1].x - c.pts[0].x) : 0, runs = [];
        c.pts.forEach((p, k) => { if (k && Math.abs(p.x - c.pts[k - 1].x) <= 3 * dx) runs[runs.length - 1].push(p); else runs.push([p]); });
        runs.forEach(run => { g += `<polyline fill="none" stroke="${s.color}" stroke-width="1.5" points="${run.map(p => X(p.x).toFixed(1) + ',' + Y(p.y).toFixed(1)).join(' ')}"><title>${esc(c.label)}</title></polyline>`; });
      });
      if (s.fit && s.points.length > 1) {
        const xs = s.points.map(p => p.x), a = Math.min(...xs), b = Math.max(...xs);
        g += `<line x1="${X(a)}" y1="${Y(s.fit.a + s.fit.b * a)}" x2="${X(b)}" y2="${Y(s.fit.a + s.fit.b * b)}" stroke="${s.color}" stroke-width="2" opacity=".6"/>`;
      }
      if (s.line && s.points) g += `<polyline fill="none" stroke="${s.color}" stroke-width="2" ${s.dash ? 'stroke-dasharray="6 4"' : ''} points="${s.points.map(p => X(p.x) + ',' + Y(p.y)).join(' ')}"/>`;
      (s.points || []).forEach(p => {
        g += `<circle cx="${X(p.x)}" cy="${Y(p.y)}" r="${s.dash ? 3.5 : 5}" fill="${s.dash ? '#fff' : s.color}" stroke="${s.dash ? s.color : '#fff'}" stroke-width="2"><title>${esc(p.label || '')}</title></circle>`;
      });
    });
    const leg = o.series.length > 1 ? `<div class="legend">${o.series.map(s => `<span><i class="${s.points && !s.line ? 'dot' : ''}" style="background:${s.color};${s.dash ? 'opacity:.55' : ''}"></i>${esc(s.name)}</span>`).join('')}</div>` : '';
    const ttl = o.title + (S.demo ? '（模擬數據）' : '');
    el.innerHTML = `<div class="cap">${esc(ttl)}</div>${leg}<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(ttl)}">${g}</svg>`;
  }
  function ext(a) { let lo = Math.min(...a), hi = Math.max(...a); if (lo === hi) { lo -= 1; hi += 1; } return [lo, hi]; }
  function ticks(a, b, n) {
    const step0 = (b - a) / n, mag = Math.pow(10, Math.floor(Math.log10(step0))), err = step0 / mag;
    const step = (err >= 5 ? 10 : err >= 2 ? 5 : err >= 1.5 ? 2 : 1) * mag;
    const out = []; for (let t = Math.ceil(a / step) * step; t <= b + 1e-9; t += step) out.push(+t.toFixed(10)); return out;
  }
  const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
  const fmt = v => Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? (+v.toFixed(1)).toString() : (+v.toFixed(3)).toString();
  function slope(x, y) {
    if (x.length < 2) return { a: 0, b: 0 };
    const mx = M.mean(x), my = M.mean(y), sxx = x.reduce((s, v) => s + (v - mx) ** 2, 0);
    const b = sxx ? x.reduce((s, v, i) => s + (v - mx) * (y[i] - my), 0) / sxx : 0;
    return { a: my - b * mx, b };
  }
  const f2 = v => (v === null || v === undefined || !isFinite(v)) ? '' : v.toFixed(2);
  const f3 = v => (v === null || v === undefined || !isFinite(v)) ? '' : v.toFixed(3);
  const sgn = v => (v >= 0 ? '+' : '') + v.toFixed(2);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // ───────── 事件 ─────────
  function tryJoin() {
    if (!S.spec || !S.ref) return;
    try { join(); } catch (e) { $('loadMsg').innerHTML += `<div class="msg warn">${esc(e.message)}</div>`; }
  }
  function readFile(input, cb) {
    const f = input.files[0]; if (!f) return;
    const r = new FileReader();
    r.onload = () => { try { cb(r.result); } catch (e) { $('loadMsg').innerHTML = `<div class="msg warn">${esc(f.name + '：' + e.message)}</div>`; } };
    r.readAsText(f, 'utf-8');
  }
  $('fSpec').onchange = () => {
    const fs = [...$('fSpec').files]; if (!fs.length) return;
    Promise.all(fs.map(f => f.text().then(text => ({ name: f.name, text })))).then(list => {
      try {
        const inno = list.filter(o => isInno(o.text));
        if (inno.length && inno.length < list.length) throw new Error('選到的檔案混了兩種格式：' + list.filter(o => !isInno(o.text)).map(o => o.name).join('、') + ' 不是 InnoSpectra 掃描檔。');
        if (!inno.length && list.length > 1) throw new Error('一次選多個檔只支援 InnoSpectra 的掃描檔；合併好的光譜表請只選一個。');
        S.demo = false; S.spec = inno.length ? readInnoFiles(list) : readSpectra(list[0].text);
        $('btnDemoTruth').hidden = true;
        const i = S.spec.inno;
        $('mergeBox').hidden = !i;
        if (i) {
          $('mergeMsg').textContent = `已合併 ${i.files} 個 InnoSpectra 掃描檔 → ${S.spec.rows.length} 條光譜、${new Set(S.spec.rows.map(r => r.bottle)).size} 個樣品` + (i.regrid ? `（${i.regrid} 個檔波長格點不同，已內插對齊）` : '') + '。';
          if (!S.ref) $('loadMsg').innerHTML = '<div class="msg ok">光譜已讀入，請再選主表 CSV。</div>';
        }
        tryJoin();
      } catch (e) { $('mergeBox').hidden = true; $('loadMsg').innerHTML = `<div class="msg warn">${esc(e.message)}</div>`; }
    });
  };
  $('btnMerged').onclick = () => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob(['\ufeff' + wideCSV(S.spec)], { type: 'text/csv' }));
    a.download = 'spectra_merged.csv'; a.click(); URL.revokeObjectURL(a.href);
  };
  $('fRef').onchange = () => readFile($('fRef'), t => { S.demo = false; S.ref = readReference(t); $('btnDemoTruth').hidden = true; tryJoin(); });
  $('btnDemo').onclick = () => { $('mergeBox').hidden = true; S.demo = true; S.spec = readSpectra(DEMO.spectra); S.ref = readReference(DEMO.reference); tryJoin(); $('btnDemoTruth').hidden = false; };
  $('btnDemoTruth').onclick = () => { S.ref = readReference(DEMO.reference_teacher); refreshTruth(); };
  $('fTruth').onchange = () => readFile($('fTruth'), t => { S.ref = readReference(t); refreshTruth(); });
  function refreshTruth() {
    // 只更新真值與顯示，不重建模型、不增加預測次數
    S.data.meta.forEach(m => Object.assign(m, S.ref[m.bottle] ? { category: S.ref[m.bottle].category, sugarType: S.ref[m.bottle].sugarType } : {}));
    renderPreds();
    if (!S.preds) $('predTable').innerHTML = '<div class="msg warn">真值已載入，但你還沒預測。真值不會被拿去建模。</div>';
  }
  ['selPrep', 'wlMin', 'wlMax', 'exMin', 'exMax'].forEach(id => $(id).addEventListener('change', () => { if (S.data) { drawRaw(); recompute(); } }));
  ['lvA', 'lvB'].forEach(id => $(id).addEventListener('change', () => { $(id).dataset.touched = '1'; afterLV(); }));
  $('chkLeak').onchange = drawLeak;
  $('btnPredict').onclick = predictTest;
  $('btnExport').onclick = exportCSV;
})();
