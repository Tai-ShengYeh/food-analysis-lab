var CFG=window.CFG||{};
var slides=[].slice.call(document.querySelectorAll('.slide'));
var total=slides.length,cur=0;
var prog=document.getElementById('progress'),pageInfo=document.getElementById('pageInfo'),secTag=document.getElementById('section-tag');
function show(i){
  cur=Math.max(0,Math.min(total-1,i));
  document.querySelectorAll('video').forEach(function(v){v.pause()});
  var frame=slides[cur].querySelector('iframe[data-src]');if(frame&&!frame.src){frame.src=frame.dataset.src;}
  slides.forEach(function(s,k){s.classList.toggle('active',k===cur)});
  prog.style.width=((cur+1)/total*100)+'%';
  pageInfo.textContent=(cur+1)+' / '+total;
  secTag.textContent='— '+(slides[cur].dataset.section||'')+' —';
  var ch=slides[cur].dataset.chart; if(ch) initChart(ch);
  var g=slides[cur].dataset.game; if(g) initGame(g);
  fitSlide(); setTimeout(fitSlide,80);
}
/* Scale the active slide down (never up) so it always fits the window,
   whatever the browser zoom, window size or projector resolution. */
function fitSlide(){
  slides.forEach(function(s){var e=s.querySelector('.slide-inner'); if(e){e.style.transform='';}});
  if(window.innerWidth<=640) return;           /* phones keep the scrolling layout */
  var s=slides[cur], el=s&&s.querySelector('.slide-inner'); if(!el) return;
  var cs=getComputedStyle(s);
  var availH=s.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom);
  var availW=s.clientWidth-parseFloat(cs.paddingLeft)-parseFloat(cs.paddingRight);
  var h=el.scrollHeight, w=el.scrollWidth;
  if(!h||!w) return;
  var k=Math.min(1,availH/h,availW/w);
  if(k<1){el.style.transformOrigin='center center';el.style.transform='scale('+Math.max(k,0.4).toFixed(3)+')';}
}
window.addEventListener('resize',fitSlide);
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(fitSlide);}
document.addEventListener('click',function(){setTimeout(fitSlide,60)});
function next(){show(cur+1)} function prev(){show(cur-1)}
function toggleFs(){if(!document.fullscreenElement){document.documentElement.requestFullscreen&&document.documentElement.requestFullscreen()}else{document.exitFullscreen&&document.exitFullscreen()}}
document.addEventListener('keydown',function(e){
  if(e.target.closest('video,audio,input,select,textarea,button,[contenteditable]')) return;
  if(e.key==='ArrowRight'||e.key===' '){e.preventDefault();next()}
  else if(e.key==='ArrowLeft'){prev()}
  else if(e.key==='f'||e.key==='F'){toggleFs()}
});
document.addEventListener('click',function(e){
  if(e.target.closest('.no-nav')) return;
  if(e.target.closest('button,input,select,textarea,a,.chip,.opt,.bucket')) return;
  var x=e.clientX/window.innerWidth;
  if(x>0.72) next(); else if(x<0.28) prev();
});

/* ---------- charts ---------- */
var chartDone={};
function initChart(id){
  if(chartDone[id]||typeof Chart==='undefined'||!CFG.charts||!CFG.charts[id]) return; chartDone[id]=1;
  Chart.defaults.font.family="'Noto Sans TC',sans-serif"; Chart.defaults.color='#48597a';
  var c=CFG.charts[id];
  var el=document.getElementById('chart_'+id); if(!el) return;
  var ds=c.datasets.map(function(d){return {label:d.label,data:d.data,
    backgroundColor:d.color||'#1f6feb',borderColor:d.color||'#1f6feb',borderRadius:5,
    fill:(c.type==='line'?false:true),tension:.3}});
  new Chart(el,{type:c.type||'bar',data:{labels:c.labels,datasets:ds},
    options:{responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:(c.datasets.length>1),position:'top'}},
      scales:{y:{beginAtZero:(c.zero!==false),title:{display:!!c.yTitle,text:c.yTitle||''}}}}});
}

/* ---------- games ---------- */
var gameDone={};
function setScore(el,v){var e=document.getElementById(el);if(e)e.textContent=v}
function fb(el,msg,type){var f=document.getElementById(el);if(!f)return;f.className='fb show '+type;f.innerHTML=msg}
function initGame(g){
  if(gameDone[g])return; gameDone[g]=1;
  if(CFG.bucket&&CFG.bucket[g]) return initBucket(g);
  if(CFG.mcq&&CFG.mcq[g]) return initMCQ(g);
  if(CFG.sort&&CFG.sort[g]) return initSort(g);
  if(CFG.calc&&CFG.calc[g]) return initCalc(g);
  if(g==='cmp') return initCmp();
}

function initBucket(g){
  var cfg=CFG.bucket[g];
  var data=cfg.items.map(function(x){return {t:x.t,c:x.c,at:null}});
  var cats=cfg.cats, N=data.length;
  var pool=document.getElementById(g+'pool'), bk=document.getElementById(g+'buckets');
  var sel=null;
  bk.style.gridTemplateColumns='repeat('+cats.length+',1fr)';
  function paint(){[].slice.call(pool.children).forEach(function(c){c.classList.toggle('sel',+c.dataset.i===sel)})}
  function render(){
    pool.innerHTML=''; bk.innerHTML='';
    var placed={}; cats.forEach(function(c){placed[c]=[]});
    data.forEach(function(d,i){if(d.at)placed[d.at].push(i)});
    data.forEach(function(d,i){ if(d.at) return;
      var c=document.createElement('div');c.className='chip';c.textContent=d.t;c.dataset.i=i;
      c.onclick=function(){sel=(sel===i?null:i);paint()}; pool.appendChild(c);
    });
    cats.forEach(function(cat){
      var b=document.createElement('div');b.className='bucket';b.innerHTML='<div class="bh">'+cat+'</div>';
      placed[cat].forEach(function(i){
        var c=document.createElement('div');c.className='chip';c.textContent=data[i].t;
        c.onclick=function(){data[i].at=null;sel=null;render()}; b.appendChild(c);
      });
      b.onclick=function(e){ if(e.target!==b&&!e.target.classList.contains('bh'))return;
        if(sel!=null){data[sel].at=cat;sel=null;render()} };
      bk.appendChild(b);
    });
    paint();
  }
  render();
  document.getElementById(g+'check').onclick=function(){
    var ok=0; data.forEach(function(d){if(d.at===d.c)ok++});
    setScore(g+'score',ok+' / '+N);
    if(ok===N) fb(g+'fb',cfg.ok||'🎉 All correct!','good');
    else fb(g+'fb','Correct '+ok+'/'+N+'. '+(cfg.tip||'Adjust and try again.'),'bad');
  };
  document.getElementById(g+'reset').onclick=function(){
    data.forEach(function(d){d.at=null}); sel=null; render(); setScore(g+'score','0 / '+N);
    var f=document.getElementById(g+'fb'); if(f) f.className='fb';
  };
}

function initMCQ(g){
  var DATA=CFG.mcq[g], nq=DATA.length, idx=0, score=0, locked=false;
  var qEl=document.getElementById(g+'q'), opEl=document.getElementById(g+'opts'), nextBtn=document.getElementById(g+'next');
  function render(){
    locked=false; var d=DATA[idx];
    qEl.innerHTML='<span style="color:var(--accent)">Q'+(idx+1)+'.</span> '+d.q;
    opEl.innerHTML=''; var f=document.getElementById(g+'fb'); if(f)f.className='fb'; if(nextBtn)nextBtn.style.display='none';
    d.o.forEach(function(t,i){
      var o=document.createElement('div');o.className='opt';o.textContent=t;
      o.onclick=function(){
        if(locked)return; locked=true; var ok=(i===d.a);
        if(ok){o.classList.add('ok');score++}else{o.classList.add('no');opEl.children[d.a].classList.add('ok')}
        [].slice.call(opEl.children).forEach(function(c,k){if(k!==i&&k!==d.a)c.classList.add('dim')});
        setScore(g+'score',score+' / '+nq);
        var done=(idx>=DATA.length-1);
        var msg=(ok?'✅ Correct!':'❌ Answer: '+d.o[d.a]+'. ')+'<br>'+d.e+(done?'<br><b>Done! Total score: '+score+'/'+nq+'</b>':'');
        fb(g+'fb',msg,ok?'good':'bad');
        if(nextBtn) nextBtn.style.display=done?'none':'inline-block';
      };
      opEl.appendChild(o);
    });
  }
  if(nextBtn) nextBtn.onclick=function(){if(idx<DATA.length-1){idx++;render()}};
  render();
}

function initSort(g){
  var cfg=CFG.sort[g], steps=cfg.steps, N=steps.length;
  var order=(cfg.shuffle||steps.map(function(_,i){return i})).slice();
  var list=document.getElementById(g+'list');
  function render(){
    list.innerHTML='';
    order.forEach(function(stepIdx,pos){
      var row=document.createElement('div');row.className='sortrow';
      row.innerHTML='<div class="idx">'+(pos+1)+'</div><div class="txt">'+steps[stepIdx]+'</div>';
      var ud=document.createElement('div');ud.className='ud';
      var up=document.createElement('button');up.textContent='▲';
      up.onclick=function(){if(pos>0){var t=order[pos-1];order[pos-1]=order[pos];order[pos]=t;render()}};
      var dn=document.createElement('button');dn.textContent='▼';
      dn.onclick=function(){if(pos<order.length-1){var t=order[pos+1];order[pos+1]=order[pos];order[pos]=t;render()}};
      ud.appendChild(up);ud.appendChild(dn);row.appendChild(ud);list.appendChild(row);
    });
  }
  render();
  document.getElementById(g+'check').onclick=function(){
    var ok=0; order.forEach(function(v,i){if(v===i)ok++});
    [].slice.call(list.children).forEach(function(r,i){r.classList.toggle('ok',order[i]===i);r.classList.toggle('no',order[i]!==i)});
    setScore(g+'score',ok+' / '+N);
    if(ok===N) fb(g+'fb',cfg.ok||'🎉 Perfect order!','good');
    else fb(g+'fb','Got '+ok+'/'+N+' positions right.'+(cfg.tip||''),'bad');
  };
  document.getElementById(g+'reset').onclick=function(){
    order=(cfg.shuffle||steps.map(function(_,i){return i})).slice().reverse(); render();
    var f=document.getElementById(g+'fb'); if(f)f.className='fb'; setScore(g+'score','— / '+N);
  };
}

function initCalc(g){
  var cfg=CFG.calc[g];
  document.getElementById(g+'check').onclick=function(){
    var v=parseFloat(document.getElementById(g+'in').value);
    if(isNaN(v)){fb(g+'fb','Enter a number first.','info');return}
    if(Math.abs(v-cfg.answer)<=(cfg.tol||0.05)){
      setScore(g+'score','✓ Correct'); fb(g+'fb',cfg.ok||('🎉 Correct! The answer is '+cfg.answer),'good');
    } else { setScore(g+'score','Try again'); fb(g+'fb',cfg.bad||'Recalculate and try again.','bad'); }
  };
  var hb=document.getElementById(g+'hint');
  if(hb) hb.onclick=function(){fb(g+'fb',cfg.hint||'Hint: substitute step by step using the formula.','info')};
}

function stars(n){return '★★★★★'.slice(0,n)+'☆☆☆☆☆'.slice(0,5-n)}
function initCmp(){
  if(!CFG.cmp) return;
  var cols=CFG.cmp.cols, rows=CFG.cmp.rows.slice(), dir={};
  var tb=document.querySelector('#cmpTable tbody');
  function draw(){ tb.innerHTML=''; rows.forEach(function(r){
    var tr=document.createElement('tr');
    tr.innerHTML=cols.map(function(c,ci){
      var v=r[c.k];
      if(c.star) return '<td style="color:var(--accent-2)">'+stars(v)+'</td>';
      return '<td'+(ci===0?' class="c"':'')+'>'+v+'</td>';
    }).join(''); tb.appendChild(tr); }); }
  draw();
  document.querySelectorAll('#cmpTable thead th').forEach(function(th){
    th.onclick=function(){var k=th.dataset.k,t=th.dataset.t;dir[k]=!dir[k];
      rows.sort(function(a,b){var x=a[k],y=b[k];
        if(t==='n')return dir[k]?x-y:y-x;
        return dir[k]?String(x).localeCompare(String(y),'zh-Hant'):String(y).localeCompare(String(x),'zh-Hant')});
      draw();};
  });
}
show(0);
/* ---- touch-swipe navigation (phones); next()/prev() are defined above ---- */
(function(){
  var x0=0,y0=0,t0=0,trk=false;
  document.addEventListener('touchstart',function(e){
    if(e.touches.length>1){trk=false;return;}
    var t=e.changedTouches[0]; x0=t.clientX; y0=t.clientY; t0=Date.now(); trk=true;
  },{passive:true});
  document.addEventListener('touchend',function(e){
    if(!trk) return; trk=false;
    if(e.target.closest('.no-nav,button,input,select,textarea,a,.chip,.opt,.bucket,table,.svgwrap,.checklist,.eq,.sortlist')) return;
    var t=e.changedTouches[0], dx=t.clientX-x0, dy=t.clientY-y0, dt=Date.now()-t0;
    if(dt<700 && Math.abs(dx)>48 && Math.abs(dx)>Math.abs(dy)*1.5){ if(dx<0) next(); else prev(); }
  },{passive:true});
})();
