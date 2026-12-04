'use strict';
window.SignalSearch=(()=>{
 const stop=new Set('a an and are as at be been being by can did do does for from had has have how i in into is it its me of on or our that the their them these they this those to us was were what when where which who why will with would you your about explain tell say says'.split(' '));
 const aliases={customers:'customer',suppliers:'supplier',risks:'risk',revenues:'revenue',commitments:'commitment',payments:'payment',shares:'share',repurchases:'repurchase',restrictions:'restriction',exports:'export',inventories:'inventory',expenses:'expense',sales:'sale',concentrations:'concentration'};
 const tokens=s=>(s.toLowerCase().match(/[a-z][a-z0-9-]*/g)||[]).filter(t=>!stop.has(t)).map(t=>aliases[t]||t);
 let cachedText=null,cachedIndex=null;
 function index(text){
  if(text===cachedText)return cachedIndex;
  let start=0;const chunks=[],frequencies={};
  while(start<text.length){let end=Math.min(text.length,start+1100);if(end<text.length){const at=text.lastIndexOf(' ',end-1);if(at>=start+650)end=at;}
   let left=start,right=end;if(left&&!/\s/.test(text[left-1])){while(left<right&&!/\s/.test(text[left]))left++;}while(left<right&&/\s/.test(text[left]))left++;while(right>left&&/\s/.test(text[right-1]))right--;
   const counts={};for(const t of tokens(text.slice(left,right)))counts[t]=(counts[t]||0)+1;
   const length=Object.values(counts).reduce((a,b)=>a+b,0);if(length){chunks.push({start:left,end:right,counts,length});for(const t of Object.keys(counts))frequencies[t]=(frequencies[t]||0)+1;}
   if(end===text.length)break;start=Math.max(start+1,end-180);
  }
  cachedText=text;cachedIndex={chunks,frequencies,average:chunks.reduce((s,c)=>s+c.length,0)/Math.max(1,chunks.length)};return cachedIndex;
 }
 function search(text,query,limit=3){
  if(query.trim().length<3||query.trim().length>400)throw Error('Use 3–400 characters.');
  const terms=[...new Set(tokens(query))];if(!terms.length)throw Error('Include a topic to search for.');
  const {chunks,frequencies,average}=index(text);
  const ranked=chunks.map(c=>{const matched=terms.filter(t=>c.counts[t]);const score=matched.reduce((s,t)=>s+Math.log(1+(chunks.length-frequencies[t]+.5)/(frequencies[t]+.5))*c.counts[t]*2.2/(c.counts[t]+1.2*(.25+.75*c.length/average)),0);return {...c,matched,score};}).filter(c=>c.score>0).sort((a,b)=>b.score-a.score||a.start-b.start);
  const selected=[];for(const r of ranked){if(selected.some(m=>Math.max(0,Math.min(r.end,m.end)-Math.max(r.start,m.start))>.4*Math.min(r.end-r.start,m.end-m.start)))continue;selected.push({source_id:'S'+r.start,quote:text.slice(r.start,r.end),locator:{start:r.start,end:r.end},matched_terms:r.matched});if(selected.length===limit)break;}
  return selected;
 }
 return {search};
})();
