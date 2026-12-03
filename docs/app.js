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
fetch('data.json').then(r=>{if(!r.ok)throw Error('Data unavailable');return r.json();}).then(data=>{
 const m=data.figures.metrics;
 const cards=[['Revenue · six months',`$${(m.Revenue.current/1e9).toFixed(1)}B`,`${m.Revenue.growth_percent.toFixed(1)}% year over year`],['Operating cash flow · six months',`$${(m['Operating cash flow'].current/1e9).toFixed(1)}B`,`${m['Operating cash flow'].growth_percent.toFixed(1)}% year over year`],['Operating margin',`${data.figures.operating_margin_percent.current.toFixed(1)}%`,`+${data.figures.operating_margin_change_percentage_points.toFixed(1)} percentage points`]];
 document.querySelector('#metrics').innerHTML=cards.map(c=>`<div class="metric"><small>${esc(c[0])}</small><strong>${esc(c[1])}</strong><span>${esc(c[2])}</span></div>`).join('');
 const keys=Object.keys(data.rows[0]);
 document.querySelector('#facts').innerHTML+=`<thead><tr>${keys.map(k=>'<th scope="col">'+esc(k)+'</th>').join('')}</tr></thead><tbody>${data.rows.map(r=>'<tr>'+keys.map(k=>'<td>'+esc(r[k])+'</td>').join('')+'</tr>').join('')}</tbody>`;
 document.querySelector('#filing-link').href=secLink(data.figures.source_url);
 const labels=['Management explanation','What remains unknown','Operating profitability','Earnings per share'];
 const choices=document.querySelector('#choices');
 function choose(index){
  const entry=data.examples[index];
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
