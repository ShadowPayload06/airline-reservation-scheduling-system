import {main,api,esc,stamp,title,btn,time} from './lib.js';
let pinned=new URLSearchParams(location.search).get('action'),signature='',generation=0,updating=false;
function values(obj){
 if(obj===null)return '<span class="muted">No row</span>';
 return Object.entries(obj).map(([k,v])=>'<div><strong>'+esc(k)+'</strong> '+esc(typeof v==='object'?JSON.stringify(v):v)+'</div>').join('');
}
function related(rows){
 if(!rows?.length)return '';
 return '<h3 class="topspace">Same checkout · '+esc(rows[0].kind)+'</h3><p class="uuid">'+esc(rows[0].id)+'</p><table class="evidence"><thead><tr><th>Table / key</th><th>Before</th><th>After</th></tr></thead><tbody>'+rows.map(r=>'<tr><td>'+esc(r.relation)+'<br>'+esc(r.row_key)+'</td><td>'+values(r.old_row)+'</td><td>'+values(r.new_row)+'</td></tr>').join('')+'</tbody></table>';
}
function draw(d){
 if(!d)return '<p class="notice">Waiting for your first action. Complete a checkout or scheduling change in the booking tab.</p>';
 return '<article class="card workflow"><div class="spread"><h2>'+esc(d.kind)+'</h2><span class="outcome '+(d.outcome==='Committed'?'':'bad')+'">'+esc(d.outcome)+'</span></div><p>'+esc(d.reason)+'</p><p class="uuid">'+esc(d.id)+'</p><div class="rule"></div><h3>Request</h3><p>'+Object.entries(d.request).map(([k,v])=>esc(k)+' = '+esc(typeof v==='object'?JSON.stringify(v):v)).join(' · ')+'</p><div class="rule"></div><h3>Tables and keys</h3><p>'+esc(d.keys)+'</p><h3 class="topspace">Procedure steps</h3><ol>'+d.steps.map(x=>'<li>'+esc(x)+'</li>').join('')+'<li>'+esc(d.outcome==='Committed'?'PostgreSQL committed these changes.':'PostgreSQL rolled back the business writes and saved the failure evidence.')+'</li></ol><h3>Captured evidence</h3><p class="sub">'+(d.outcome==='Committed'?'Row images captured by database triggers.':'Observed rows before the attempt and after the savepoint rollback.')+'</p><table class="evidence"><thead><tr><th scope="col">Table / key</th><th scope="col">Before</th><th scope="col">After</th></tr></thead><tbody>'+d.evidence.map(r=>'<tr><td><strong>'+esc(r.relation)+'</strong><br>'+esc(r.row_key)+'</td><td>'+values(r.old_row)+'</td><td>'+values(r.new_row)+'</td></tr>').join('')+'</tbody></table>'+related(d.related)+'<details><summary>Explanatory SQL</summary><pre>'+esc(d.sql)+'</pre></details></article>';
}
export async function refresh(force=false){
 if(updating&&!force)return;const token=++generation;updating=true;
 try{
 const p=await api('workflow'+(pinned?'?action='+encodeURIComponent(pinned):''));if(token!==generation)return;
 const sig=JSON.stringify([pinned,p.actions,p.detail?.id]);if(!force&&sig===signature)return;signature=sig;
 const parts='<div class="sectionhead topspace"><h2>Action history</h2><span class="tag">'+(pinned?'Selected action':'Following latest')+'</span></div><label class="field">Choose an action<select id="history"><option value="">Follow latest action</option>'+p.actions.map(a=>'<option value="'+esc(a.id)+'" '+(pinned===a.id?'selected':'')+'>'+esc(a.kind)+' · '+esc(a.outcome)+' · '+esc(time(a.recorded))+' · '+esc(a.id.slice(0,8))+'</option>').join('')+'</select></label><div class="topspace">'+draw(p.detail)+'</div>';
 if(!document.querySelector('#historybox'))main.innerHTML=stamp()+'<div id="historybox"></div><section class="panel"><h2>Coursework index</h2><p class="sub">Select a module to read its PostgreSQL script.</p><div class="modulelist topspace">'+p.modules.map(m=>'<button class="btn" data-act="module:'+m.id+'"><span class="num">'+String(m.id).padStart(2,'0')+'</span>'+esc(m.title)+(m.task?' · Task '+m.task:'')+'</button>').join('')+'</div><div id="sqlview"></div></section>';
 document.querySelector('#historybox').innerHTML=parts;
 }catch(e){if(token!==generation)return;signature='';main.innerHTML=stamp()+'<section class="panel">'+title('Demo access',e.status===401?'Sign in to follow your actions':e.status===403?'Demo access required':'Workflow unavailable',e.status===401?'Sign in with a demo account in the booking tab. This page will connect automatically.':e.message)+'</section>'}
 finally{if(token===generation)updating=false}
}
export function start(){refresh(true);setInterval(()=>refresh(),1900);addEventListener('storage',()=>refresh(true));addEventListener('focus',()=>refresh());document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})}
export async function choose(id){pinned=id||null;history.replaceState(null,'',pinned?'?action='+encodeURIComponent(pinned):'/database-demo');await refresh(true)}
export async function showModule(n){const m=await api('modules/'+n);const box=document.querySelector('#sqlview');box.innerHTML='<h3 class="topspace">'+esc(m.file)+'</h3><p class="sub">Owner '+esc(m.owner)+' · Display only</p><pre>'+esc(m.sql)+'</pre>';box.scrollIntoView({block:'start'})}
