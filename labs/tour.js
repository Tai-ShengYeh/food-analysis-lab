/* The player uses local MP4s and cue data so file:// previews also work. */
(() => {
'use strict';
const $=id=>document.getElementById(id), v=document.querySelector('video');
const w=Number(document.body.dataset.week), gate=window.LabReview;
const en=document.documentElement.lang==='en', t=(z,e)=>en?e:z;
const cues=JSON.parse($('cues').textContent);
const questions=w===6?[
  [22.16,13.8,'先預測奶粉的脂肪量','全脂奶粉標示脂肪 26%。直接用 Soxhlet 萃取，你預測結果會怎樣？',
   ['低於 26%','接近 26%','高於 26%'],'','先保留你的預測。等看到三次重複測定和參考方法的結果，再判斷。'],
  [58.04,49,'點選虹吸開始的位置','液面升到哪一處，萃取液就會開始大量流回燒瓶？',
   ['虹吸管的最高彎處','冷凝管的滴液口','回流管的下端'],'追蹤右側細管，想想液體要先越過哪個位置。','液面上升至虹吸管頂端，液體越過彎處並形成連續液柱後，萃取液便流回燒瓶。'],
  [101.52,87.7,'精密，為何仍然偏低？','三次結果很接近，平均 21.28%，參考方法為 25.7%。下一步最值得做什麼？',
   ['檢查乳脂是否被蛋白質、乳糖包覆','只增加重複測定次數','刪除數值最低的一次','直接用平均值替代參考值'],'三次測量已經很接近。再測十次，能改善溶劑接觸不到脂肪的問題嗎？','相差 4.42 個百分點。重複性好仍可能有系統性低估，應先檢查基質是否阻礙萃取。'],
  [128.28,111.8,'換一種食品試試','改測含有包埋脂肪的烘焙食品。要檢查直接萃取是否低估，應如何比較？',
   ['同批樣品分別用直接萃取與適用的水解後萃取法','只對同一份萃取液多秤幾次','比較兩個不同品牌的營養標示'],'要比較前處理的效果，樣品來源和稱重條件應該如何控制？','使用同批樣品、相同報告基準，比較適用方法在不同前處理下的回收情形，才能判斷基質的影響。']
]:w===13?[
  [en?17.65:21.95,0,t('一瓶可以分到兩邊嗎？','How should we split the scans?'),t('要預測一瓶新醋的酸度。A 瓶有三次重裝光譜，應如何分配？','We need to predict a new bottle. How should the three reloads of bottle A be assigned?'),
   [t('三條留在同一側','Keep all three together'),t('兩條校正，一條測試','Two in calibration, one in testing'),t('依掃描順序交替分配','Alternate by scan order')],t('數一數，這三條光譜對應幾次獨立配製？','How many independent preparations produced these scans?'),t('同瓶共享參考值與配製誤差。評估新瓶時，要依瓶號分組。','Reloads share a reference and preparation error. Split by bottle to assess new bottles.')],
  [en?93.8:105.96,en?76:85.9,t('選幾個潛在變數？','How many latent variables?'),t('隨 LV 增加，校正誤差持續下降。應根據哪個指標選擇 LV？','Training error keeps falling. Which evidence should guide LV selection?'),
   [t('校正組的分組 RMSECV 與模型簡約性','Grouped calibration RMSECV and simplicity'),t('挑最低的校正誤差 RMSEC','Minimum training RMSEC'),t('反覆比較測試 RMSEP','Repeated comparisons of test RMSEP')],t('選完模型後，還要保留哪批資料作最後驗證？','What data must stay unseen for the final test?'),t('只用校正組進行分組交叉驗證。若誤差接近，優先考慮較簡單的模型。','Use grouped CV within calibration. Favor a simpler model when errors are comparable.')],
  [en?115.55:124.57,en?94.25:106.4,t('較小的誤差，可信嗎？','Can we trust the smaller error?'),t('同事想採用逐列切分，因為它的 RMSECV 較低。哪個理由最能支持你的判斷？','A colleague favors row splitting for its lower RMSECV. Which reasoning is sound?'),
   [t('先查瓶號重疊，評估新瓶應採分組驗證','Check shared IDs and use grouped CV for new bottles'),t('只要誤差小就選逐列切分','Choose rows because the error is lower'),t('將兩個誤差平均後報告','Report the mean of both errors')],t('訓練時見過同一瓶，還能代表全新的樣品嗎？','Does a familiar bottle represent a new sample?'),t('示範中兩種切分的折數也不同。不能把差額全歸給外洩，關鍵是驗證兩側是否共享瓶號。','Fold counts also differ. The gap alone cannot measure leakage. Check for shared IDs.')],
  [en?133.08:147.14,en?116.1:125.08,t('記下你的模型決策','Record your decision'),t('把分組方式、前處理、LV 與選擇理由寫成一句話。稍後可在實驗室比對及修訂。','Explain your grouping, preprocessing and LV choice. Check and revise it in the lab.')]
]:[];
const id='lab-tour-v2-'+w, fresh=()=>({answers:{},order:{},time:0,reason:''});
let startAt=0, state=fresh(), open=false, active=-1, replay=-1, interactive=!!questions.length, review=false, last=-1;
try{Object.assign(state,JSON.parse(localStorage.getItem(id)||'{}'))}catch{}
if(state.language&&state.language!==(en?'en':'zh')){state.time=0;state.startAt=0}
function save(){
  state.startAt=startAt;
  if(!review)state.language=en?'en':'zh';
  try{localStorage.setItem(id,JSON.stringify(state))}catch{$('storage').textContent=t('目前無法儲存，請勿關閉分頁。','Storage unavailable. Keep this tab open.')}
}
const time=n=>Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0');
const btn=(label,fn,cls='')=>{const b=document.createElement('button');b.textContent=label;b.className=cls;b.onclick=fn;return b};
const a=(label,url,cls='')=>{const link=document.createElement('a');link.textContent=label;link.href=url;link.className=cls;return link};
const rail=$('rail'),task=$('task'),links=$('links'),tools=$('tools');
document.body.classList.toggle('guided',questions.length>0);
const lab=gate?gate.lab:'fat_lab.html';
const labLink=()=>a(gate?gate.label:'進入六幕萃取實驗 →',lab+(gate?'#reason':''),'primary');
function play(){
  v.play().catch(()=>{if(v.error)$('caption').textContent=t('影片無法載入，請檢查影片檔案。','Video unavailable. Check the media file.')});
}
function seek(sec,autoplay=true){v.currentTime=sec;if(autoplay)play()}
function jump(i){
  resetActive();startAt=i;v.pause();seek(questions[i][0],false);ask(i);
}
function resetActive(){
  active=-1;replay=-1;syncCaption();document.body.classList.remove('waiting');
}
function syncCaption(){
  const x=v.currentTime;
  const c=cues.find(r=>x>=r[0]&&x<r[1])||cues.findLast(r=>x>=r[1]&&x-r[1]<1.4);
  if(active>=0){$('caption').textContent=questions[active][2];return}
  if(!c){$('caption').textContent=v.ended?t('本段已結束。','End of segment.'):t('跟著影片觀察，再用數據解釋。','Observe the video and explain with evidence.');return}
  const pieces=c[2].split(en?/(?<=[.!?])\s+/:/(?<=[。？！；])/u).filter(Boolean);
  let n=(x-c[0])/(c[1]-c[0])*pieces.join('').length;
  $('caption').textContent=pieces.find(s=>(n-=s.length)<0)||pieces.at(-1);
}
function drawRail(){
 rail.replaceChildren();
 if(!questions.length||!interactive||review)return;
 const n=questions.filter((q,i)=>state.answers[i]?.done).length;
 rail.innerHTML='<strong>'+t('完成 ','Completed ')+n+' / '+questions.length+'</strong><div class="steps"></div>';
 questions.forEach((q,i)=>{
  const b=btn((state.answers[i]?.done?'✓ ':'')+time(q[0]),()=>{jump(i)},state.answers[i]?.done?'done':'');
  b.title=q[2];b.setAttribute('aria-label',time(q[0])+' '+q[2]);
  if(active===i)b.setAttribute('aria-current','step');
  rail.lastChild.append(b);
 });
}
function drawMode(){
 $('mode').replaceChildren();
 if(!questions.length||review)return;
 [true,false].forEach(mode=>{
  const b=btn(mode?t('互動練習','Practice'):t('連續播放','Continuous'),()=>{
    if(interactive===mode)return;
    interactive=mode;resetActive();drawMode();home();
  });b.setAttribute('aria-pressed',String(interactive===mode));$('mode').append(b);
 });
}
function home(){
 drawRail();
 task.innerHTML='<small>'+t(review?'操作後複習':'課前導覽',review?'RESULTS REVIEW':'PRE-LAB')+'</small><h2>'+
 (w===6?'溶劑碰得到，才量得到':review?t('核對你的決策','Check your decision'):t('先選模型，再看結果','Select before revealing results'))+'</h2>';
 const p=document.createElement('p');
 p.textContent=w===6?'洋芋片與全脂奶粉都含脂肪。同一種萃取方法，能把兩者的脂肪都量準嗎？':review?t('對照自己的設定與示範結果。已看過的測試資料不能再用作全新盲測。','Compare your settings with the demo. Seen test data are no longer blind.'):gate.instruction;
 task.append(p);
 const actions=document.createElement('div');actions.className='actions';
 if(questions.length&&matchMedia('(max-width:900px)').matches)task.prepend(actions);
 else task.append(actions);
 if(v.paused&&!v.ended)actions.append(btn(v.currentTime>1?t('繼續觀看','Resume'):t('播放影片','Play video'),play,'primary'));
 else if(questions.length&&!v.ended)actions.append(btn(t('暫停影片','Pause video'),()=>v.pause()));
 if(w!==6||v.ended)actions.append(labLink());
 if(!review&&open)actions.append(btn(t('觀看結果解說','Results review'),startReview));
 if(review)actions.append(btn(t('回到課前練習','Return to pre-lab'),()=>{location.hash='';location.reload()}));
 if(interactive&&!review){
  questions.forEach((q,i)=>{
   const b=btn('',()=>jump(i),'chapter');
   b.innerHTML='<time>'+time(q[0])+'</time>'+q[2]+(state.answers[i]?.done?' ✓':'');task.append(b);
  });
 }
 if(v.ended&&questions.length&&!review)summary();
}
function summary(){
 const r=Object.values(state.answers);
 const div=document.createElement('div');div.className='result';
 div.textContent=t('首次答對 '+r.filter(x=>x.firstCorrect).length+' 題，修正答對 '+r.filter(x=>x.corrected).length+' 題。'+(w===6?'第一題只記錄預測。':'決策理由不自動評分。'),'First try '+r.filter(x=>x.firstCorrect).length+' · Corrected '+r.filter(x=>x.corrected).length+'. Your rationale is not graded.');
 task.append(div);
}
function replayPart(i){
 resetActive();startAt=i;replay=i;home();seek(questions[i][1]);
 v.scrollIntoView({block:'nearest'});
}
function diagram(order){
 const box=document.createElement('figure');
 box.innerHTML='<svg viewBox="0 0 320 155" role="group" aria-label="虹吸位置示意，點選標記"><path d="M90 12V34 M120 12V34 M67 37V122H145V37 M145 108H164V48Q164 26 183 26T202 48V138" stroke="#28516a" stroke-width="4" fill="none"/><path d="M69 75H143V120H69Z M145 106H162V75H166V111H145Z" fill="#a0dbef"/><path d="M105 40Q91 58 105 60Q119 58 105 40" fill="#3493b7"/></svg>';
 const svg=box.firstChild;
 [[183,26],[105,22],[202,136]].forEach(([x,y],k)=>{
  const idx=order.indexOf(k),letter='ABC'[idx];
  const g=document.createElementNS(svg.namespaceURI,'g');
  g.innerHTML='<circle cx="'+x+'" cy="'+y+'" r="18" fill="#12685b"/><text x="'+x+'" y="'+(y+6)+'" fill="white" font-size="17" text-anchor="middle">'+letter+'</text>';
  g.style.cursor='pointer';g.setAttribute('role','button');g.setAttribute('aria-label',letter);g.setAttribute('tabindex','0');
  g.onclick=()=>task.querySelectorAll('.choice')[idx]?.click();
  g.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();g.onclick()}};
  svg.append(g);
 });
 task.append(box);
}
function ask(i){
 v.pause();active=i;replay=-1;state.time=questions[i][0];syncCaption();document.body.classList.add('waiting');drawRail();
 if(document.fullscreenElement===v)document.exitFullscreen().catch(()=>{});
 const q=questions[i], r=state.answers[i]??={tries:0};
 task.innerHTML='<small>'+t('第 '+(i+1)+' 站','STEP '+(i+1))+'　 /　'+time(q[0])+'</small><h2 tabindex="-1">'+q[2]+'</h2><p>'+q[3]+'</p>';
 if(w===6&&i===2&&state.answers[0]?.done){
  const p=document.createElement('p');p.textContent='你原先預測：'+questions[0][4][state.answers[0].first];task.append(p);
 }
 if(w===13&&i===2)task.insertAdjacentHTML('beforeend','<div class="result">RMSECV (% w/v) · SNV · 2 LV<br>'+t('依瓶分組','By bottle')+'　0.3999<br>'+t('逐列切分','By row')+'　0.3407</div>');
 const notice=document.createElement('div');notice.id='notice';notice.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='actions';
 const again=btn(t('重看這段','Replay segment'),()=>replayPart(i));
 if(!q[4]){
  const label=document.createElement('label');label.textContent=t('我的選擇與理由','Decision and evidence');
  const txt=document.createElement('textarea');txt.value=state.reason;txt.placeholder=t('我選擇…，因為…','I chose … because …');
  txt.oninput=()=>{state.reason=txt.value;r.done=false;save();drawRail()};
  label.append(txt);task.append(label);
  actions.append(btn(t('儲存並進入實驗','Save and open lab'),()=>{
   if(!txt.value.trim()){notice.textContent=t('請先寫下選擇理由。','Enter your rationale first.');txt.focus();return}
   r.done=true;state.reason=txt.value.trim();save();location.href=lab+'?from=tour#reason';
  },'primary'),again);
  if(open)actions.append(btn(t('看結果解說','Review results'),startReview));
  summary();
 }else{
  if(!state.order[i]){
    const order=q[4].map((_,j)=>j);
    for(let j=order.length-1;j>0;j--){const k=Math.floor(Math.random()*(j+1));[order[j],order[k]]=[order[k],order[j]]}
    state.order[i]=order;
  }
  const order=state.order[i],predict=w===6&&i===0;
  if(w===6&&i===1)diagram(order);
  const choices=[];
  function render(){
    choices.forEach((b,k)=>{
      b.disabled=!!r.done&&order[k]!==r.last;
      b.className='choice'+(r.last===order[k]?(predict?' picked':r.last===0?' good':' bad'):'');
    });
    notice.className=r.done?'':'hint';
    notice.textContent=r.done?((predict?'預測已記錄。':r.last===0?t('答對了！','Correct. '):t('再看一次原理。','Review the evidence. '))+q[6]):r.tries?t('提示：','Hint: ')+q[5]:'';
    actions.replaceChildren(again);
    if(r.done){
     if(!predict&&r.last!==0)actions.prepend(btn(t('再選一次','Try again'),()=>{r.done=false;render();save();drawRail()}));
     actions.prepend(btn(t('繼續觀看 →','Continue →'),()=>{resetActive();home();play();v.scrollIntoView({block:'nearest'})},'primary'));
    }
  }
  order.forEach((k,j)=>{
   const b=btn('',()=>{
     if(r.done)return;
     if(r.tries===1&&r.last===k){notice.textContent=t('請試試另一個選項，或重看片段。','Try a different option or replay the segment.');return}
     if(!r.tries){r.first=k;r.firstCorrect=!predict&&k===0}
     r.last=k;r.tries++;
     r.done=predict||k===0||r.tries>=2;
     if(!predict&&k===0&&!r.firstCorrect)r.corrected=true;
     save();render();drawRail();
     // Feedback changes the card height after the initial scroll to the question.
     actions.scrollIntoView({block:'nearest'});
   },'choice');
   b.innerHTML='<b>'+('ABCD'[j])+'</b>'+q[4][k];choices.push(b);task.append(b);
  });
  render();
 }
 task.append(notice,actions);save();
 task.querySelector('h2').focus({preventScroll:true});task.scrollIntoView({block:'nearest'});
 if(actions.querySelector('.primary'))actions.scrollIntoView({block:'nearest'});
}
function check(){
 syncCaption();
 const x=v.currentTime;
 if(Math.floor(x)!==last&&!review&&v.readyState>0){last=Math.floor(x);state.time=x;save()}
 if(!interactive||review||active!==-1||v.seeking)return;
 if(x<(questions[startAt]?.[0]||0)-.6&&replay<0)startAt=0;
 const i=replay>=0?replay:questions.findIndex((q,j)=>j>=startAt&&!state.answers[j]?.done&&q[0]<=x);
 if(i>=0&&x>=questions[i][0]){
   if(x>questions[i][0]+.06)v.currentTime=questions[i][0];
   ask(i);
 }
}
function startReview(){
 if(!open||!gate)return;
 resetActive();review=true;drawMode();
 v.src=gate.full+'.mp4';
 v.addEventListener('loadedmetadata',()=>{seek(gate.cut);home()},{once:true});
}
function downloads(){
 links.replaceChildren(a(t('六幕互動實驗','Six-act lab'),lab));
 if(w===6)links.append(a('原版 YouTube ↗','https://youtu.be/cahqlfnhYFs'));
 else if(open){
  for(const [name,url] of [['MP4',gate.full+'.mp4'],['SRT',gate.full+'.srt'],[t('旁白稿','Script'),'animations/narration_'+(en?'en':'zh')+'.txt']]){
   const link=a(name,url);link.download='';links.append(link);
  }
 }
}
document.querySelector('footer').innerHTML=(w===6?'預測題不計分。':t('課堂模擬資料，僅供練習。','Simulated data for practice. '))+t(' 進度只保存在這台裝置的瀏覽器。',' Progress stays in this browser.')+' <span id="storage"></span>';
tools.append(btn(t('↶ 退回 10 秒','↶ 10 s'),()=>{resetActive();home();seek(Math.max(0,v.currentTime-10))}),
 btn(t('放大影片','Enlarge'),e=>{const wide=document.body.classList.toggle('wide');e.target.textContent=wide?t('還原','Restore'):t('放大影片','Enlarge');v.scrollIntoView({block:'nearest'})}));
if(questions.length)tools.append(btn(t('重做練習','Restart'),()=>{
 if(!confirm(t('清除本片練習與進度？實驗筆記與測試揭露紀錄會保留。','Clear video progress only? Lab notes and exposure history will remain.')))return;
 state=fresh();save();location.replace(location.pathname+'?restart='+Date.now());
}));
v.addEventListener('timeupdate',check);
v.addEventListener('seeked',()=>{if(active>=0&&Math.abs(v.currentTime-questions[active][0])>.45){resetActive();home()}check()});
v.addEventListener('play',()=>{if(active>=0){v.pause();task.scrollIntoView({block:'nearest'})}else home()});
v.addEventListener('ended',()=>{check();if(active===-1)home()});
v.addEventListener('pause',()=>{if(active<0)home()});
if(gate)gate.watch(value=>{
 open=value;downloads();
 if(open&&location.hash==='#review'&&!review)startReview();
 else if(active<0)home();
});
if(!review&&state.time>1){
 const restore=()=>{if(state.time<v.duration||questions.some((q,i)=>!state.answers[i]?.done&&q[0]<=state.time)){startAt=state.startAt||0;seek(Math.min(state.time,v.duration-.05),false)}home()};
 if(v.readyState)restore();else v.addEventListener('loadedmetadata',restore,{once:true});
}
drawMode();downloads();home();syncCaption();
})();
