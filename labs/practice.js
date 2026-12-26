/* Six-act practice. Store semantic choices, never their displayed position. */
window.Practice = (() => {
  'use strict';
  const en = document.documentElement.lang === 'en';
  const tr = (zh,english) => en ? english : zh;
  const tips = {
    12: [
      ['比較列數和樣品光譜數。','Compare row count with the number of spectra.'],
      ['旋轉投影軸，觀察投影點的散布。','Rotate the axis and inspect the spread of the projections.'],
      ['一個很小的波動除以很小的標準差，會怎麼變？','What happens when a small fluctuation is divided by a small SD?'],
      ['橫軸若是波數，圖上的一點還代表一瓶油嗎？','On a wavenumber axis, does a point represent a bottle?'],
      ['PCA 計算時是否使用了真偽標籤？','Were authenticity labels used to fit PCA?'],
      ['先找出這次量測和另外兩次的差異。','Compare this scan with the other two replicates.']
    ],
    13: [
      ['想想三條光譜來自幾瓶獨立配製的樣品。','Count the independently prepared bottles.'],
      ['遮住濃度欄，哪個方法仍能計算？','Which method still works if the concentration column is hidden?'],
      ['選好模型後，還需要哪一批資料作最後檢查？','Which data must remain untouched for the final check?'],
      ['除了誤差，也看每折兩側有沒有相同瓶號。','Check for shared bottle IDs across each fold.'],
      ['改設定時，你已知道了哪些資訊？','What did you already know when you changed settings?'],
      ['想想相同誤差搭配不同濃度範圍會怎樣。','Consider equal errors over different concentration ranges.']
    ],
    14: [
      ['先只保留大於 1 的值，再想它們的平方平均會落在哪裡。','Consider the mean of squared values all greater than one.'],
      ['選波長時，驗證折有沒有被看見？','Which data were visible during variable selection?'],
      ['檢查六個分數的範圍與總和。','Check the range and sum of the six scores.'],
      ['在混淆矩陣中，找出真正屬於這一類的整列。','Find the row for all actual members of this class.'],
      ['把擾動分解成投影與殘差兩部分。','Split the perturbation into projection and residual.'],
      ['檢查樣品有哪些訊號無法由模型重建。','Which parts of the spectrum cannot be reconstructed?']
    ],
    15: [
      ['比較兩種配方相同、光譜雜訊不同的情況。','Imagine identical recipes with different spectral noise.'],
      ['將 G1 的五個點與全班格點並排看。','Compare the five G1 points with the full grid.'],
      ['寫出分母的三個質量項。','Write out all three masses in the denominator.'],
      ['換一個亂數種子，觀察漂移線是否消失。','Change the seed and inspect the drift line.'],
      ['用最大架的瓶數計算每輪時間，別忘記兩次重裝。','Time the largest rack and count both reloads.'],
      ['比較同一瓶的差異與不同配方的差異。','Compare within-bottle and between-recipe variation.']
    ],
    16: [
      ['兩條重裝光譜共享哪些誤差來源？','Which errors do two reloads share?'],
      ['畫出選 LV 和開盲樣的先後次序。','Put LV selection and blind testing on a timeline.'],
      ['把 E 寫成 A 與 S 的函數。','Write E as a function of A and S.'],
      ['切換歸一化，比較係數與殘差。','Toggle normalization and compare coefficients and residuals.'],
      ['查核估計用的樣品與獨立低濃度樣品是否相同。','Check whether independent low-level samples were validated.'],
      ['先看 T² 和 Q 所回答的問題。','What do T² and Q tell you first?']
    ]
  };
  const yes = {15:[1,2,5],16:[0,3,5]};
  function setup(state,w) {
    if (state.practice?.version===2) return;
    if (yes[w]) {
      const old=state.predictions || state.answers;
      // Keep prior responses to reworded questions separate from new scores.
      if (Object.values(old).some(Boolean)) state.priorAnswers={...old};
      for (const i of yes[w]) {
        if (state.predictions) {old[i]='';state.checked[i]=false;}
        else delete old[i];
      }
    }
    const count=w<15?3:2;
    const positions=Array.from({length:6},(_,i)=>i%count);
    for(let i=5;i>0;i--){
      const j=Math.floor(Math.random()*(i+1));
      [positions[i],positions[j]]=[positions[j],positions[i]];
    }
    state.practice={version:2,positions,records:{}};
  }
  function correct(w,i){
    return w<14?'correct':w===14?'0':yes[w].includes(i)?'yes':'no';
  }
  function order(state,w,i,values) {
    setup(state,w);
    const a=values.slice();
    const key=w<15?0:Number(!yes[w].includes(i));
    const [answer]=a.splice(key,1);
    if(i%2) a.reverse();
    a.splice(state.practice.positions[i],0,answer);
    return a;
  }
  function binary(state,w,i){
    return order(state,w,i,['yes','no']).map(v=>'<option value="'+v+'">'+(v==='yes'?tr('是','Yes'):tr('否','No'))+'</option>').join('');
  }
  function record(state,w,i,value) {
    if(!value)return;
    const ok=value===correct(w,i);
    const r=state.practice.records[i]??={first:value,firstCorrect:ok,attempts:0,wrong:0};
    r.attempts++;
    if(!ok)r.wrong++;
    r.latest=value;
    r.latestCorrect=ok;
    if(ok&&!r.firstCorrect)r.corrected=true;
  }
  function feedback(state,w,i,value,why) {
    if(!value)return tr('先作預測，選好後看提示。','Make a prediction before reading feedback.');
    const r=state.practice.records[i];
    if(value===correct(w,i))return (r?.corrected?tr('修正後正確。','Correct after revision. '):tr('正確。','Correct. '))+why;
    const lead=tr(w===15?'再想一想。':'再想想。','Reconsider. ');
    return lead+(r?.wrong>=2?tr('解析：','Explanation: ')+why:tr(...tips[w][i]));
  }
  function summary(state) {
    const records=Object.values(state.practice.records);
    const first=records.filter(r=>r.firstCorrect).length;
    const revised=records.filter(r=>r.corrected).length;
    return tr(' · 首次答對 '+first+' 題 · 修正答對 '+revised+' 題',' · First try '+first+' · Corrected '+revised);
  }
  return {setup,order,binary,record,feedback,summary};
})();
