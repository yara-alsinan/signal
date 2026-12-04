'use strict';
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const inline = s => esc(s).replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/\*([^*]+)\*/g,'<em>$1</em>');
function markdown(text){
  let list=false,html='';
  for(const line of text.split('\n')){
    const item=line.match(/^\s*(?:[-*]|\d+\.)\s+(.+)/);
    if(item){if(!list){html+='<ul>';list=true;}html+='<li>'+inline(item[1])+'</li>';continue;}
    if(list){html+='</ul>';list=false;}
    const head=line.match(/^(#{1,6})\s+(.+)/);
    if(head){const level=Math.max(2,Math.min(3,head[1].length));html+=`<h${level}>${inline(head[2])}</h${level}>`;}
    else if(line.startsWith('> '))html+='<blockquote>'+inline(line.slice(2))+'</blockquote>';
    else if(line.trim())html+='<p>'+inline(line)+'</p>';
  }
  return html+(list?'</ul>':'');
}
function secLink(url){const u=new URL(url);if(u.protocol!=='https:'||u.hostname!=='www.sec.gov')throw Error('Unexpected source');return u.href;}
fetch('data.json?v=workspace-20261203-1').then(r=>{if(!r.ok)throw Error('Data unavailable');return r.json();}).then(data=>{
 const m=data.figures.metrics;
 const cards=[['Revenue · six months',`$${(m.Revenue.current/1e9).toFixed(1)}B`,`${m.Revenue.growth_percent.toFixed(1)}% year over year`],['Operating cash flow · six months',`$${(m['Operating cash flow'].current/1e9).toFixed(1)}B`,`${m['Operating cash flow'].growth_percent.toFixed(1)}% year over year`],['Operating margin',`${data.figures.operating_margin_percent.current.toFixed(1)}%`,`+${data.figures.operating_margin_change_percentage_points.toFixed(1)} percentage points`]];
 cards.push(['Net income · six months',`$${(m['Net income'].current/1e9).toFixed(1)}B`,`${m['Net income'].growth_percent.toFixed(1)}% year over year`],['Diluted GAAP EPS',`$${m['Diluted EPS'].current.toFixed(2)}`,`${m['Diluted EPS'].growth_percent.toFixed(1)}% · rounded reported EPS`],['Weighted-average diluted shares',`${(m['Diluted weighted-average shares'].current/1e9).toFixed(3)}B`,'233 million fewer shares']);
 renderDashboard(data);
 setupEvidenceSearch(data);
 document.querySelector('#metrics').innerHTML=cards.map(c=>`<div class="metric"><small>${esc(c[0])}</small><strong>${esc(c[1])}</strong><span>${esc(c[2])}</span></div>`).join('');
 const keys=Object.keys(data.rows[0]);
 document.querySelector('#facts').innerHTML+=`<thead><tr>${keys.map(k=>'<th scope="col">'+esc(k)+'</th>').join('')}</tr></thead><tbody>${data.rows.map(r=>'<tr>'+keys.map(k=>'<td>'+esc(r[k])+'</td>').join('')+'</tr>').join('')}</tbody>`;
 document.querySelector('#filing-link').href=secLink(data.figures.source_url);
 const labels=['Management explanation','What remains unknown','Operating profitability','Earnings per share'];
 const choices=document.querySelector('#choices');
 function choose(index){
  const entry=data.examples[index];
  window.signalSelectedExample=entry;
  document.querySelector('#download-brief').onclick=()=>{
   const sourceText=Object.entries(entry.result.sources).map(([id,s])=>`<h3>[${esc(id)}] ${esc(s.section||'Financial comparison')}</h3><p><a href="${esc(secLink(s.source_url))}">SEC source</a></p><pre>${esc(s.quote||'See the financial comparison table on the demo.')}</pre><p>${esc(s.limitation)}</p>`).join('');
   const html=`<!doctype html><meta charset="utf-8"><title>Signal research brief</title><style>body{font:16px/1.7 system-ui;max-width:900px;margin:40px auto;padding:20px;color:#17253c}pre{white-space:pre-wrap;font:inherit}h1{color:#236b61}</style><h1>Signal · Recorded research brief</h1><p>${esc(entry.question)}</p><p>Saved ${esc(entry.created_at)} · Historical filing August 26, 2026 · Original review status: ${esc(entry.review_status)}</p><p>Original recorded AI answer; exporting does not verify claims or refresh data.</p><pre>${esc(entry.result.answer)}</pre><h2>Financial context</h2>${document.querySelector('#facts').outerHTML}<h2>Evidence</h2>${sourceText}`;
   const url=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='Signal-Recorded-Research-Brief.html';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  choices.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
  document.querySelector('#question').textContent=entry.question;
  document.querySelector('#record-date').textContent=`Saved ${entry.created_at.slice(0,10)} · original review status: ${entry.review_status}. Viewing this example does not refresh its data.`;
  document.querySelector('#answer').innerHTML=markdown(entry.result.answer);
  if(index===3){const note=document.createElement('p');note.className='notice';note.textContent='Review note: The 203 million repurchase disclosure is in MD&A, rather than Note 3 as this saved answer states. Rounded EPS also limits attributing the entire EPS-growth gap to share-count changes. The original answer is retained for inspection.';document.querySelector('#answer').append(note);}
  const sources=document.querySelector('#sources');sources.replaceChildren();
  for(const [id,source] of Object.entries(entry.result.sources)){
    const detail=document.createElement('details');
    const title=document.createElement('summary');title.textContent=`[${id}] ${source.section||'Financial figures and calculations'}`;detail.append(title);
    const a=document.createElement('a');a.href=secLink(source.source_url);a.textContent='Open SEC filing ↗';detail.append(a);
    if(source.quote){const quote=document.createElement('blockquote');quote.textContent=source.quote;detail.append(quote);}
    if(source.retrieval_method){const method=document.createElement('p');method.textContent=source.retrieval_method;detail.append(method);}
    const limit=document.createElement('p');limit.textContent=source.limitation;limit.className='muted';detail.append(limit);sources.append(detail);
  }
 }
 data.examples.forEach((e,i)=>{const b=document.createElement('button');b.textContent=labels[i];b.type='button';b.addEventListener('click',()=>choose(i));choices.append(b);});choose(0);
}).catch(()=>{document.querySelector('#error').hidden=false;});

function comparisonChart(title,unit,series){
 const max=Math.max(...series.flatMap(s=>[s.prior,s.current]))*1.22||1;
 const colors=['#9dbdb2','#236b61'];let svg=`<svg viewBox="0 0 480 290" role="img" aria-label="${esc(title)}. Prior and current six-month values, ${esc(unit)}.">`;
 for(let i=0;i<=4;i++){const value=max*i/4,y=230-180*i/4;svg+=`<line x1="52" y1="${y}" x2="468" y2="${y}" stroke="#dfe7ee"/><text x="43" y="${y+4}" text-anchor="end" font-size="10" fill="#64738a">${value.toFixed(1)}</text>`;}
 series.forEach((s,i)=>{const cx=52+(i+.5)*416/series.length;[s.prior,s.current].forEach((v,j)=>{const h=v/max*180,x=cx-39+j*41;svg+=`<rect x="${x}" y="${230-h}" width="33" height="${h}" rx="4" fill="${colors[j]}"><title>${esc(s.label)} · ${j?'current':'prior'}: ${v.toFixed(2)} ${esc(unit)}</title></rect><text x="${x+16.5}" y="${222-h}" text-anchor="middle" font-size="11" fill="#31445e">${v.toFixed(2)}</text>`;});svg+=`<text x="${cx}" y="255" text-anchor="middle" font-size="11" fill="#52617a">${esc(s.label)}</text>`;});
 return `<div class="chart-box"><h3>${esc(title)}</h3><p class="muted">${esc(unit)}</p>${svg}</svg><div class="chart-legend"><span><i style="background:#9dbdb2"></i>Six months ended Jul 27, 2025</span><span><i style="background:#236b61"></i>Six months ended Jul 26, 2026</span></div></div>`;
}
function growthChart(data){
 const rows=data.charts.growth;const max=Math.max(...rows.map(r=>r['Growth (%)']))*1.18;
 let svg='<svg viewBox="0 0 480 290" role="img" aria-label="Year-over-year growth across five financial measures, in percent">';
 rows.forEach((r,i)=>{const y=23+i*49,v=r['Growth (%)'],w=v/max*270;svg+=`<text x="5" y="${y+18}" font-size="11" fill="#52617a">${esc(r.Measure)}</text><rect x="145" y="${y}" width="${w}" height="27" rx="5" fill="#236b61"><title>${esc(r.Measure)}: ${v.toFixed(1)}%</title></rect><text x="${154+w}" y="${y+18}" font-size="11" fill="#236b61">${v.toFixed(1)}%</text>`;});
 return `<div class="chart-box"><h3>Year-over-year growth</h3><p class="muted">Percent · reported rounded EPS</p>${svg}</svg><p class="muted">Growth in income, EPS and cash flow measures different aspects of performance.</p></div>`;
}
function renderDashboard(data){
 const m=data.figures.metrics,c=data.charts;
 const metric=(key,label,scale=1)=>({label,prior:m[key].prior/scale,current:m[key].current/scale});
 const views={
  'Business growth':()=>comparisonChart('Sales and cash generation','USD billions',[metric('Revenue','Revenue',1e9),metric('Operating cash flow','Operating cash flow',1e9)])+growthChart(data),
  'Profitability and cash':()=>comparisonChart('Operating margin','Percent',[{label:'Operating margin',...data.figures.operating_margin_percent}])+comparisonChart('Operating cash flow / revenue','Percent · descriptive ratio, not a quality score',[{label:'Cash flow / revenue',...c.cash_conversion_percent}]),
  'Annual history':()=>annualChart(data),
  'Per-share performance':()=>comparisonChart('Diluted GAAP EPS','USD per share · reported rounded EPS',[metric('Diluted EPS','Diluted EPS')])+comparisonChart('Weighted-average diluted shares','Billions of shares',[metric('Diluted weighted-average shares','Diluted shares',1e9)])
 };
 const choices=document.querySelector('#chart-choices');Object.entries(views).forEach(([name,render])=>{const b=document.createElement('button');b.textContent=name;b.type='button';b.setAttribute('aria-pressed','false');b.onclick=()=>{for(const child of choices.children)child.setAttribute('aria-pressed',String(child===b));document.querySelector('#charts').innerHTML=render();if(name==='Annual history')attachAnnualControls(data);};choices.append(b);});choices.children[0].click();
 const changes=[[c.cash_gap_pp.toFixed(1)+' pp','Revenue growth ahead of cash-flow growth'],['+'+data.figures.operating_margin_change_percentage_points.toFixed(1)+' pp','Operating-margin change'],[c.cash_conversion_change_pp.toFixed(1)+' pp','Change in operating cash flow / revenue']];
 document.querySelector('#change-monitor').innerHTML=changes.map(([v,s])=>`<div><strong>${esc(v)}</strong><span>${esc(s)}</span></div>`).join('');
}
function setupEvidenceSearch(data){
 let filing=null;const input=document.querySelector('#evidence-query'),results=document.querySelector('#search-results');
 async function run(){
  results.textContent='Searching the saved filing…';
  try{
   if(!filing){const response=await fetch(data.filing_search.filename);if(!response.ok)throw Error();const text=await response.text();const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));const hash=[...new Uint8Array(digest)].map(v=>v.toString(16).padStart(2,'0')).join('');if(hash!==data.filing_search.sha256)throw Error();filing=text;}
   const matches=window.SignalSearch.search(filing,input.value);results.replaceChildren();
   const status=document.createElement('p');status.className='muted';status.textContent=`${matches.length} candidate excerpts · searched ${data.filing_search.characters.toLocaleString()} characters · exact text locations retained`;results.append(status);
   if(!matches.length){const p=document.createElement('p');p.textContent='No matching excerpts for this query. Try different topic words; this does not prove that the filing lacks relevant information.';results.append(p);}
   matches.forEach((m,i)=>{const box=document.createElement('section');box.className='source-match';const h=document.createElement('h3');h.textContent=`Match ${i+1} · [${m.source_id}]`;const p=document.createElement('p');p.textContent=m.quote;const caption=document.createElement('p');caption.className='muted';caption.textContent=`Text characters ${m.locator.start}–${m.locator.end} · matched words: ${m.matched_terms.join(', ')}`;const a=document.createElement('a');a.href=secLink(data.figures.source_url);a.textContent='Open SEC filing ↗';box.append(h,p,caption,a);results.append(box);});
  }catch{results.textContent='The saved filing could not be searched or validated. Enter a topic of 3–400 characters, reload and try again.';}
 }
 document.querySelector('#evidence-form').addEventListener('submit',e=>{e.preventDefault();run();});
 for(const topic of ['Customer concentration','Export restrictions China','Purchase commitments suppliers']){const b=document.createElement('button');b.textContent=topic;b.type='button';b.onclick=()=>{input.value=topic;run();};document.querySelector('#search-topics').append(b);}
}

function annualChart(data){
 const rows=data.annual_history.rows,series=[['Revenue','#236b61'],['Operating cash flow','#719ea0'],['Net income','#d09c59']];
 const max=Math.max(...rows.flatMap(r=>series.map(([name])=>(r[name]||0)/1e9)))*1.15;
 let svg='<svg viewBox="0 0 900 330" role="img" aria-label="Eight annual periods of NVIDIA revenue, operating cash flow and net income in billions of dollars">';
 for(let j=0;j<=4;j++){const y=255-210*j/4;svg+=`<line x1="65" x2="870" y1="${y}" y2="${y}" stroke="#dfe7ee"/><text x="52" y="${y+4}" text-anchor="end" font-size="11" fill="#64738a">${(max*j/4).toFixed(0)}</text>`;}
 rows.forEach((r,i)=>{const x=65+i*805/(rows.length-1);svg+=`<text x="${x}" y="280" text-anchor="middle" font-size="11" fill="#64738a">${esc(r['Period end'])}</text>`;});
 for(const [name,color] of series){const points=rows.map((r,i)=>r[name]===null?null:[65+i*805/(rows.length-1),255-r[name]/1e9/max*210,r]).filter(Boolean);svg+=`<polyline points="${points.map(p=>p[0]+','+p[1]).join(' ')}" fill="none" stroke="${color}" stroke-width="3"/>`;for(const [x,y,r] of points)svg+=`<circle cx="${x}" cy="${y}" r="5" fill="${color}"><title>${esc(name)} · ${esc(r['Period end'])}: $${(r[name]/1e9).toFixed(2)}B</title></circle>`;}
 return `<div class="chart-box" style="grid-column:1/-1"><h3>Annual financial history</h3><p class="muted">USD billions · fiscal period ends · available as of ${esc(data.annual_history.as_of)}</p>${svg}<line id="annual-focus" x1="870" x2="870" y1="35" y2="255" stroke="#64738a" stroke-dasharray="4"/></svg><label for="annual-year">Inspect a fiscal period</label><input id="annual-year" type="range" min="0" max="${rows.length-1}" value="${rows.length-1}"><div id="annual-readout" class="change-monitor"></div><div class="chart-legend">${series.map(([n,c])=>`<span><i style="background:${c}"></i>${esc(n)}</span>`).join('')}</div><p class="muted">${esc(data.annual_history.selection_method)} ${esc(data.annual_history.limitations)}</p></div>`;
}

function attachAnnualControls(data){
 const input=document.querySelector('#annual-year');if(!input)return;
 function update(){const i=Number(input.value),row=data.annual_history.rows[i],x=65+i*805/(data.annual_history.rows.length-1);document.querySelector('#annual-focus').setAttribute('x1',x);document.querySelector('#annual-focus').setAttribute('x2',x);
 document.querySelector('#annual-readout').innerHTML=['Revenue','Operating cash flow','Net income'].map(name=>`<div><strong>${row[name]===null?'Unavailable':'$'+(row[name]/1e9).toFixed(2)+'B'}</strong><span>${esc(name)} · annual period ended ${esc(row['Period end'])}</span></div>`).join('');}
 input.addEventListener('input',update);update();
}
