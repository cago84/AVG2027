const $=id=>document.getElementById(id);
const fmt=s=>{const p=s.split('-');return p[2]+'/'+p[1]};
const fmtLong=s=>new Date(s+'T12:00').toLocaleDateString('fr-FR',{weekday:'long',day:'numeric',month:'long'});
const todayIso=(()=>{const t=new Date();return t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0')})();
const all=DATA.weeks.flatMap((w,wi)=>w.days.map((d,di)=>({wi,di})));
const findToday=()=>all.find(x=>DATA.weeks[x.wi].days[x.di].date===todayIso);
let wi=0,di=0,tab='plan';
const hit=findToday();
if(hit){wi=hit.wi;di=hit.di}
function setTheme(t){document.documentElement.dataset.theme=t;localStorage.setItem('theme',t)}
setTheme(localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'));
const SCALES=[1,1.12,1.25,1.4];
let sc=+localStorage.getItem('scale')||0;
function applyScale(){document.documentElement.style.setProperty('--fs',SCALES[sc])}
applyScale();
const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const col=n=>n>=8?'#2e9e5b':n>=5?'#e8a317':'#d9534f';
function go(n){wi=n;di=Math.min(di,DATA.weeks[wi].days.length-1);render()}
function render(){
  const w=DATA.weeks[wi],d=w.days[di];
  const pc=DATA.phaseColors[w.phase]||'#ccc',tc=t=>DATA.typeColors[t]||'#ddd';
  const dark=document.documentElement.dataset.theme==='dark';
  const ps=w.days.filter(x=>x.pct!=null),ns=w.days.filter(x=>x.note!=null);
  const wk=ps.length?`<span class="chip">✔ ${Math.round(ps.reduce((a,x)=>a+x.pct,0)/ps.length)}% · ★ ${(ns.reduce((a,x)=>a+x.note,0)/ns.length).toFixed(1).replace('.',',')}/10</span>`:'';
  const h=$('head');h.style.setProperty('--c',pc);
  h.innerHTML=`<div class="top"><button id="prev" aria-label="Semaine précédente">‹</button>
    <h1>🏃 Semaine ${w.num}<small>du ${fmt(w.start)} au ${fmt(w.end)}</small></h1>
    <button id="next" aria-label="Semaine suivante">›</button>
    <button id="zoom" title="Taille du texte">A+</button>
    <button id="today" title="Aujourd'hui">📍</button>
    <button id="theme" title="Mode clair/sombre">${dark?'☀️':'🌙'}</button></div>
    <div class="stats"><span class="chip phase">${esc(w.phase)}</span><span class="chip">📊 ${w.volume} km</span>
    <span class="chip">⛰ Sortie longue ${w.longRun} km</span>${wk}</div>
    <div class="goal">🎯 ${esc(w.goal)}</div>`;
  $('days').innerHTML=w.days.map((x,i)=>`<button class="d tint ${i===di?'sel':''} ${x.date===todayIso?'today':''}" data-i="${i}" style="--c:${tc(x.type)}">${x.note!=null?`<span class="ok" style="background:${col(x.note)}">${x.note}</span>`:(x.done||x.analysis?'<span class="ok" style="background:#2e9e5b">✓</span>':'')}${x.day.slice(0,3)}<b>${x.date.slice(8)}</b></button>`).join('');
  const c=$('card');c.style.setProperty('--c',tc(d.type));
  const grid=d.type==='Repos'?'':`<div class="grid"><div class="k"><span>Allure cible</span>${esc(d.pace)}</div>
    <div class="k"><span>FC cible</span>${esc(d.hr)}</div><div class="k"><span>Km estimés</span><b>${d.km} km</b></div>
    <div class="k wide"><span>Remplaçable par vélo en salle</span>🚴 ${esc(d.bike)}</div></div>`;
  const hasDone=!!(d.done||d.analysis);
  const cur=hasDone?tab:'plan';
  const body=cur==='done'?(d.done||'Pas de données réalisées.'):cur==='ana'?(d.analysis||"Pas d'analyse."):d.content;
  const score=d.pct!=null||d.note!=null?`<div class="score">${d.pct!=null?`<div class="bar"><i style="width:${Math.min(d.pct,100)}%;background:${col(d.pct/10)}"></i><b>${d.pct}% exécuté</b></div>`:'<div class="bar"></div>'}${d.note!=null?`<div class="nt" style="background:${col(d.note)}">${d.note}<small>/10</small></div>`:''}</div>`:'';
  const tabs=hasDone?`<div class="tabs"><button data-t="plan" class="${cur==='plan'?'on':''}">Prévu</button>
    <button data-t="done" class="${cur==='done'?'on':''}">Réalisé</button>
    <button data-t="ana" class="${cur==='ana'?'on':''}">Analyse</button></div>`:'';
  c.innerHTML=`<span class="badge">${esc(d.type)}${hasDone?' ✅':''}</span><h2>${esc(d.title)}</h2><div class="date">${fmtLong(d.date)}</div>
    ${tabs}${score}<div class="content">${esc(body)}</div>${grid}`;
  c.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{tab=b.dataset.t;render()});
  $('prev').onclick=()=>{if(wi>0)go(wi-1)};
  $('next').onclick=()=>{if(wi<DATA.weeks.length-1)go(wi+1)};
  $('zoom').onclick=()=>{sc=(sc+1)%SCALES.length;localStorage.setItem('scale',sc);applyScale()};
  $('today').onclick=()=>{const t=findToday();wi=t?t.wi:0;di=t?t.di:0;render()};
  $('theme').onclick=()=>{setTheme(dark?'light':'dark');render()};
  document.querySelectorAll('.d').forEach(b=>b.onclick=()=>{di=+b.dataset.i;tab='plan';render()});
}
render();
