/* A learning sequence, not access control. Exposure stays on this device. */
window.LabReview = (() => {
  'use strict';
  const w=Number(document.currentScript.dataset.week);
  const en=document.documentElement.lang==='en', tr=(z,e)=>en?e:z;
  const ext=en?'.en.html':'.html';
  const lab={13:'pls_lab',14:'vip_plsda_lab',16:'sweetener_model_lab'}[w]+ext;
  const cut={13:[147.3,133.25],14:[108.75,105],16:[97.42,85.5]}[w][+en];
  const key={13:'w13-pls-exposure-v1',14:'w14-test-exposure-v1',16:'w16-exposure-v1'}[w];
  const lang=en?'en':'zh', full='animations/w'+w+'_tour_'+lang;
  const instruction=tr('先依校正資料記錄選擇理由，再鎖定並揭露測試結果。','Use calibration evidence to justify your settings, then lock and reveal the test.');
  const label=tr('前往第 '+(w===13?'五':'二')+' 幕鎖定模型','Lock the model in act '+(w===13?5:2));
  function unlocked(){
    try {
      const r=JSON.parse(localStorage.getItem(key)||'{}');
      return !!(w===13?r.seen:w===14?r.events?.length:r.exposed);
    }catch{return false;}
  }
  function watch(fn){
    let prev;
    function update(){
      const next=unlocked();
      if(next!==prev){prev=next;fn(next);}
    }
    ['pageshow','focus','storage'].forEach(n=>window.addEventListener(n,update));
    update();
  }
  function installLab(){
    const button=document.getElementById(w===14?'reveal':'lock');
    if(!button)return;
    const link=document.createElement('a');
    link.className='watch-review';
    link.href='tour'+ext+'#review';
    link.textContent=tr('回到影片，從結果解說開始播放 →','Return to the video for the results →');
    link.style.cssText='display:inline-block;padding:10px 14px;margin:10px 0;background:#e2f5ef;color:#075b4b;border-radius:8px;font-weight:700';
    button.after(link);
    const update=()=>{link.style.display=unlocked()?'inline-block':'none'};
    update();
    button.addEventListener('click',()=>queueMicrotask(update));
    if(location.hash==='#reason') requestAnimationFrame(()=>document.getElementById('reason').scrollIntoView({block:'center'}));
  }
  function deck(){
    const section=document.querySelector('[data-slide="w'+w+'-tour"]');
    const v=section.querySelector('video');
    const blocked={13:[17,18,19,20,26,27],14:[9],16:[8,12,14,20,24]}[w];
    const views=blocked.map(n=>document.querySelector('section[data-slide="'+n+'"]')).filter(Boolean);
    const note=section.querySelector('.review-note');
    for(const slide of views){
      const gate=document.createElement('div');
      gate.className='review-gate no-nav';
      gate.style.cssText='max-width:660px;margin:auto;text-align:center;font-size:1.25rem;line-height:1.8;padding:24px';
      gate.innerHTML='<h2>'+tr('操作後解說','Results review')+'</h2><p>'+instruction+'</p><a class="btn" href="'+lab+'#reason">'+label+'</a>';
      slide.append(gate);
    }
    watch(open=>{
      for(const slide of views){
        slide.querySelector('.slide-inner').style.display=open?'':'none';
        slide.querySelector('.review-gate').hidden=open;
      }
      note.textContent=open?tr('已揭露測試，可複習全片。','Results revealed. Full replay available.'):instruction;
      if(open){
        v.querySelector('track').src=full+'.vtt';
        v.src=full+'.mp4';
      }
      if(typeof window.fitSlide==='function')window.fitSlide();
    });
  }
  if(document.querySelector('section[data-slide="w'+w+'-tour"]'))deck();
  return {w,lab,cut,full,label,instruction,unlocked,watch,installLab};
})();
