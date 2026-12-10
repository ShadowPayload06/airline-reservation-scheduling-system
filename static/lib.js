export const main=document.querySelector('#main');
export const state={user:null,csrf:'',airports:[],search:{travellers:'1',cabin:'Economy',sort:'best'},seats:[]};
export const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const money=v=>'₹'+Number(v).toLocaleString('en-IN');
export const hh=v=>v?.slice(11,16)||'';
export const time=v=>v?new Intl.DateTimeFormat('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(v)):'';
export async function api(path,data){
 const res=await fetch('/api/'+path,{method:data===undefined?'GET':'POST',cache:'no-store',headers:{'Content-Type':'application/json','X-CSRF-Token':state.csrf},body:data===undefined?undefined:JSON.stringify(data)});
 const p=await res.json();if(!res.ok){const e=new Error(p.error||'Request failed.');e.status=res.status;throw e;}return p;
}
export async function session(){const p=await api('session');state.user=p.user;state.csrf=p.csrf;}
export function btn(label,act,primary=false,extra=''){return '<button class="btn '+(primary?'primary':'')+'" type="button" data-act="'+esc(act)+'" '+extra+'>'+esc(label)+'</button>'}
export function options(items,selected){return items.map(([v,t])=>'<option value="'+esc(v)+'" '+(String(v)===String(selected)?'selected':'')+'>'+esc(t)+'</option>').join('')}
export function field(label,name,content){return '<label class="field">'+esc(label)+content+'</label>'}
export const input=(l,n,value='',type='text',extra='')=>field(l,n,'<input required name="'+esc(n)+'" type="'+esc(type)+'" value="'+esc(value)+'" '+extra+'>');
export const select=(l,n,items,v)=>field(l,n,'<select name="'+esc(n)+'">'+options(items,v)+'</select>');
export const submit=t=>'<button class="btn primary" type="submit">'+esc(t)+'</button>';
export const data=form=>Object.fromEntries(new FormData(form));
export function alertUser(s){const n=document.querySelector('#alert');n.textContent=s;clearTimeout(alertUser.timer);alertUser.timer=setTimeout(()=>n.textContent='',6500)}
export function notify(){localStorage.setItem('airline.changed',Date.now().toString())}
export function title(k,t,desc=''){return '<div class="eyebrow">'+esc(k)+'</div><h1 class="display">'+esc(t)+'</h1>'+(desc?'<p class="muted lede">'+esc(desc)+'</p>':'')}
export function result(r){
 const links=state.user?.can_demo?r.actions.map(([k,a])=>'<a class="btn" target="_blank" rel="noopener" href="/database-demo?action='+encodeURIComponent(a)+'">Explain this action · '+esc(k)+'</a>').join(''):'';
 return '<section class="card ticket"><span class="outcome '+(r.ok?'':'bad')+'">'+(r.ok?'Committed':'Rolled back')+'</span><h2 class="topspace">'+esc(r.reason)+'</h2>'+(r.reference?'<p>Booking reference</p><p class="uuid">'+esc(r.reference)+'</p>':'')+'<div class="actions">'+links+'</div></section>';
}
export function stamp(){return '<div class="flowbar"><span class="eyebrow">Database workflow</span><span>PostgreSQL · Read-only action history</span></div>'}
