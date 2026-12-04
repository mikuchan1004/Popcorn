// Node-only regression harness: runs the production adapter with simulated browser history and API.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'../frontend/kmrd-ui.js'),'utf8');
const base='http://127.0.0.1:8000/assets/genre.html';
const genres=['공포','액션','코미디','드라마'];
const noop=()=>{};
function mount(href, shared){
 const main={innerHTML:''}, calls=[], events={}, windowEvents={};
 const hist=shared||{entries:[href],index:0};
 const loc={get href(){return hist.entries[hist.index]},get search(){return new URL(this.href).search},get protocol(){return new URL(this.href).protocol}};
 const history={pushState(_a,_b,url){hist.entries.splice(hist.index+1);hist.entries.push(url);hist.index++},back(){hist.index--;windowEvents.popstate()},forward(){hist.index++;windowEvents.popstate()}};
 const ctx={URL,URLSearchParams,location:loc,history,console,setTimeout,clearTimeout,document:{addEventListener(k,f){(events[k]??=[]).push(f)},querySelector(s){return s==='#app main'?main:null},querySelectorAll(){return []},createElement(){const label={textContent:""};return {querySelector:()=>label,remove:noop}},body:{classList:{toggle:noop},append:noop}},window:{addEventListener(k,f){windowEvents[k]=f},popcornHealthReady:Promise.resolve()},CURRENT_PAGE:'genre',screen:'genre',source:0,searchQuery:'',apiAvailable:false,show:noop,responsiveMenus:noop,hydrateArtwork:noop,hydratePerson:noop,hydrateProfiles:noop,posterFailure:noop,compactMode:()=>false,rewriteLinks:noop,syncPopupLock:noop,syncUserAvatar:noop,enhancePersonCards:noop,initPopular:noop,esc:s=>String(s),title:(a,b)=>a+b,pageURL:s=>s,toast:noop,
 apiGet:async p=>{if(p.includes('/home'))return {source:'KMRD',genres};const q=new URL(p,'http://test').searchParams;calls.push({genres:q.getAll('genre'),page:Number(q.get('page'))});return {source:'KMRD',genres,total:100,page:Number(q.get('page')),page_size:24,items:[]}}};
 vm.createContext(ctx);vm.runInContext(source+'\ninstallKMRD(); show("genre");',ctx);
 function click(attr,val){const b={dataset:{[attr]:val},hasAttribute:n=>n==='data-'+attr.replace(/[A-Z]/g,m=>'-'+m.toLowerCase())};const e={target:{closest:s=>s.includes('[data-kg]')?b:null},preventDefault:noop,stopImmediatePropagation:noop};events.click.forEach(f=>f(e))}
 return {hist,loc,history,calls,main,click};
}
const settle=()=>new Promise(r=>setImmediate(r));
async function check(m,gs,p=1){await settle();assert.deepEqual(m.calls.at(-1),{genres:gs,page:p});const u=new URL(m.loc.href);assert.deepEqual(u.searchParams.getAll('genre'),gs);assert.equal(Number(u.searchParams.get('page')||1),p);for(const g of genres)assert.ok(m.main.innerHTML.includes(`data-kg="${g}" aria-pressed="${gs.includes(g)}"`));}
(async()=>{
 const m=mount(base+'?genre='+encodeURIComponent('공포'));await check(m,['공포']);
 m.click('kg','공포');await check(m,[]);
 m.click('kg','액션');await check(m,['액션']);
 m.click('kg','코미디');await check(m,['액션','코미디']);
 m.click('kpage','2');await check(m,['액션','코미디'],2);
 // Simulate the detail document and a full reload of its preceding genre history entry.
 m.hist.entries.push('http://127.0.0.1:8000/assets/detail.html?kmrd_movie=123');m.hist.index++;m.hist.index--;
 const restored=mount(m.loc.href,m.hist);await check(restored,['액션','코미디'],2);
 restored.history.back();await check(restored,['액션','코미디']);
 restored.history.forward();await check(restored,['액션','코미디'],2);
 restored.click('kgReset','');await check(restored,[]);
 restored.history.back();await check(restored,['액션','코미디'],2);
 restored.history.forward();await check(restored,[]);
 console.log('Genre history regression: selection, multi-genre, pagination, detail return/reload, back, forward, reset passed');
})().catch(e=>{console.error(e);process.exitCode=1});
