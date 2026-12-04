// Code-only DOM checks: no browser, screenshots, or external network requests.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {parseHTML}=require(process.env.SIGNAL_TEST_MODULES ? path.join(process.env.SIGNAL_TEST_MODULES,'linkedom') : 'linkedom');
const root=path.resolve(__dirname,'../docs');
function environment(file){
 const {window,document}=parseHTML(fs.readFileSync(path.join(root,file),'utf8'));
 Object.defineProperty(window.HTMLSelectElement.prototype,'value',{configurable:true,get(){const o=this.querySelector('option[selected]')||this.querySelector('option');return o?(o.getAttribute('value')??o.textContent):'';},set(value){for(const o of this.querySelectorAll('option')){if((o.getAttribute('value')??o.textContent)===String(value))o.setAttribute('selected','');else o.removeAttribute('selected');}}});
 window.location={href:'http://local-test/'};
 const store=new Map(),storage={getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
 const ctx=vm.createContext({window,document,console,Blob,Response,DecompressionStream,TextEncoder,TextDecoder,URL,crypto:require('node:crypto').webcrypto,localStorage:storage,setTimeout,clearTimeout,
  fetch:async url=>{const name=String(url).split('?')[0];if(!['data.json','filing.txt','market-data.json.gz'].includes(name))throw Error('External network forbidden: '+url);return new Response(fs.readFileSync(path.join(root,name)));}});
 return {window,document,ctx,store};
}
const tick=()=>new Promise(r=>setTimeout(r,100));
(async()=>{
 const a=environment('index.html');
 for(const file of ['search.js','app.js','notebook.js'])vm.runInContext(fs.readFileSync(path.join(root,file),'utf8'),a.ctx,{filename:file});
 await tick();assert.equal(a.document.querySelectorAll('.metric').length,6);assert(a.document.querySelector('#error').hasAttribute('hidden'));
 const buttons=a.document.querySelectorAll('#chart-choices button');assert.equal(buttons.length,4);
 for(const b of buttons){b.click();assert(a.document.querySelector('#charts svg'));if(b.textContent==='Annual history'){const slider=a.document.querySelector('#annual-year');assert(slider);slider.value='0';slider.dispatchEvent(new a.window.Event('input'));assert(a.document.querySelector('#annual-readout').textContent.includes('2019-01-27'));}}
 const q=a.document.querySelector('#evidence-query');q.value='customer concentration';a.document.querySelector('#evidence-form').dispatchEvent(new a.window.Event('submit',{cancelable:true}));await tick();
 assert(a.document.querySelector('#search-results').textContent.includes('Concentration of Revenue'));
 a.document.querySelector('#note-question').value='Is customer concentration changing?';a.document.querySelector('#note-status').value='Investigating';
 a.document.querySelector('#notebook-form').dispatchEvent(new a.window.Event('submit',{cancelable:true}));
 assert.equal(JSON.parse(a.store.get('signal.researchNotebook.v1')).length,1);
 assert(a.document.querySelector('#note-message').textContent.includes('Saved'));
 console.log('Research site: six metrics, four chart views, validated full-filing search and browser-local notebook passed.');
 const b=environment('market.html');vm.runInContext(fs.readFileSync(path.join(root,'market.js'),'utf8'),b.ctx,{filename:'market.js'});await tick();await tick();
 assert.equal(b.document.querySelector('#companyCount').textContent,'33');assert.equal(b.document.querySelector('#selectedSymbol').textContent,'NVDA');
 assert(b.document.querySelector('#priceChart path'));assert(b.document.querySelector('#compareChart path'));
 assert.equal(b.document.querySelectorAll('.map-bubble').length,33);assert(b.document.querySelectorAll('#dipTable tr').length>0);
 assert(b.document.querySelector('#outcomeSummary').textContent.includes('historical Dip Watch events'));
 b.document.querySelector('#market-draft').click();
 const draft=JSON.parse(b.store.get('signal.marketDraft.v1'));assert(draft.question.includes('NVDA'));assert.equal(b.window.location.href,'index.html#notebook');
 const c=environment('index.html');c.store.set('signal.marketDraft.v1',JSON.stringify(draft));vm.runInContext(fs.readFileSync(path.join(root,'notebook.js'),'utf8'),c.ctx);assert(c.document.querySelector('#note-question').value.includes('NVDA'));assert(c.document.querySelector('#note-message').textContent.includes('draft'));
 console.log('Stock Sense archive: price explorer, indexed peers, market map, dip flags, retrospective outcomes and market-to-notebook draft passed.');
})().catch(e=>{console.error(e);process.exitCode=1;});
