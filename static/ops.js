import {main,state as s,api,esc,btn,input,select,submit,data,title,options,result,notify,money} from './lib.js';
let ops;
function scheduleForm(f={}){
 const a=s.airports.map(x=>[x.code,x.code+' · '+x.city]);
 return '<form id="schedule" class="stack"><input type="hidden" name="id" value="'+esc(f.id)+'"><div class="grid2">'+input('Flight number','number',f.number||'','text','maxlength="12"')+
 select('Aircraft','plane',ops.planes.map(x=>[x.id,x.registration+' · '+x.model]),f.plane)+select('Origin','origin',a,f.origin)+select('Destination','destination',a,f.destination)+
 input('Departure · IST','departure',f.departure?.slice(0,16),'datetime-local')+input('Arrival · IST','arrival',f.arrival?.slice(0,16),'datetime-local')+
 input('Economy fare · ₹','fare',f.fare,'number','min="1"')+'<label class="field">Crew · Ctrl to select several<select name="crew" multiple size="3">'+ops.crew.map(c=>'<option value="'+c.id+'" '+(f.crew?.includes(c.id)?'selected':'')+'>'+esc(c.callsign)+'</option>').join('')+'</select></label></div>'+submit('Save schedule')+'</form>';
}
export async function operations(){
 ops=await api('operations');s.airports=(await api('home')).airports;
 main.innerHTML=title('Staff desk','Flight operations')+'<section class="panel"><div class="sectionhead"><h2>Schedule editor</h2>'+select('Edit flight','editflight',[['','New departure'],...ops.flights.filter(f=>f.status==='Scheduled').map(f=>[f.id,f.number+' · '+f.departure.slice(0,10)+' · '+f.status])],'')+'</div><div id="scheduleform">'+scheduleForm()+'</div></section><div class="grid2 topspace"><form class="card stack" id="plane"><h2>Aircraft</h2><p class="sub">Use an existing registration to update its model. Seat rows are set when an aircraft is added.</p>'+input('Registration','registration')+input('Model','model')+input('Seat rows','rows','8','number','min="3" max="40"')+submit('Save aircraft')+'</form><form class="card stack" id="crew"><h2>Crew</h2><p class="sub">Use an existing callsign to change its supervisor.</p>'+input('Callsign','callsign')+select('Supervisor','supervisor',[['','No supervisor'],...ops.crew.map(c=>[c.id,c.callsign])],'')+submit('Save crew')+'</form></div>';
}
export function edit(el){if(el.name==='editflight')document.querySelector('#scheduleform').innerHTML=scheduleForm(ops.flights.find(f=>f.id===Number(el.value)))}
function table(headers,rows){
 return rows.length?'<div class="table-scroll"><table class="desk-table"><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(value=>'<td>'+esc(value)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'<p class="sub">No records.</p>';
}
export async function admin(){
 const p=await api('admin');
 const groups=[['overview','Overview'],['schedules','Schedules and inventory'],['airports','Airports and routes'],['reservations','Reservations and payments'],['accounts','Account permissions'],['history','Action history']];
 const section=(id,html)=>'<section class="card" id="desk-'+id+'"><h2>'+groups.find(g=>g[0]===id)[1]+'</h2>'+html+'</section>';
 const stats=[['Scheduled flights',p.flights.filter(f=>f.status==='Scheduled').length],['Paid reservations',p.reservations.length],['Net revenue',money(p.reports.reduce((n,r)=>n+Number(r.net_inr),0))],['Refunds issued',money(p.reservations.reduce((n,r)=>n+Number(r.refunded||0),0))]];
 const cancellable=p.reservations.filter(r=>r.status==='Confirmed'&&Date.parse(r.departure)>Date.now());
 const upcoming=p.flights.filter(f=>f.status==='Scheduled');
 main.innerHTML=title('Administration','Airline control desk')+'<div class="desk-layout"><nav class="card desk-nav" aria-label="Management sections">'+groups.map(([id,name])=>btn(name,'desk:'+id)).join('')+btn('Open operations','ops',true)+'</nav><div class="stack">'+
 section('overview','<div class="desk-stats">'+stats.map(([k,v])=>'<div><span>'+k+'</span><strong>'+v+'</strong></div>').join('')+'</div><details><summary>Revenue by flight</summary>'+table(['Flight','Route','Paid bookings','Net revenue'],p.reports.map(r=>[r.number,r.origin+' → '+r.destination,r.paid_bookings,money(r.net_inr)]))+'</details>')+
 section('schedules',btn('Manage schedules, aircraft and crew','ops',true)+table(['Flight','Departure (IST)','Route','Status','Aircraft','Assigned crew','Occupied / capacity'],p.flights.map(f=>[f.number,f.departure.slice(0,16).replace('T',' '),f.origin+' → '+f.destination,f.status,f.registration,f.roster.join(', ')||'Unassigned',f.occupied+' / '+f.capacity]))+
 (upcoming.length?'<details><summary>Cancel a scheduled flight</summary><form id="withdraw" class="stack topspace">'+select('Scheduled departure','id',upcoming.map(f=>[f.id,f.number+' · '+f.origin+' → '+f.destination+' · '+f.departure.slice(0,16)]))+'<label><input type="checkbox" required> Cancel this departure and refund its confirmed reservations.</label>'+submit('Confirm flight cancellation')+'</form></details>':''))+
 section('airports',table(['Code','City','Airport','Latitude','Longitude'],p.airports.map(a=>[a.code,a.city,a.name,a.lat,a.lon]))+
 '<details><summary>Add or edit airport</summary><form id="airport" class="stack topspace"><p>Use an existing code to update its airport.</p><div class="grid2">'+input('IATA code','code','','text','maxlength="3" pattern="[A-Za-z]{3}"')+input('Airport name','name')+input('City','city')+input('Latitude','lat','','number','min="-90" max="90" step="any"')+input('Longitude','lon','','number','min="-180" max="180" step="any"')+'</div>'+submit('Save airport')+'</form></details><details><summary>Scheduled routes</summary>'+table(['From','To','All departures','Upcoming'],p.routes.map(r=>[r.origin,r.destination,r.departures,r.upcoming]))+btn('Schedule a route','ops')+'</details>')+
 section('reservations',table(['Booking reference','Account','Flight','Cabin / seats','Booking','Paid','Method','Refund'],p.reservations.map(r=>[r.ref,r.display_name,r.number,r.cabin+' · '+r.seats.join(', '),r.status,money(r.total),r.method,r.refunded?money(r.refunded):'—']))+
 (cancellable.length?'<details><summary>Cancel a reservation and issue refund</summary><form id="adminCancel" class="stack">'+select('Reservation','ref',cancellable.map(r=>[r.ref,r.number+' · '+r.display_name+' · '+r.ref]))+'<label><input type="checkbox" required> Cancel the remaining confirmed legs of this itinerary.</label>'+submit('Confirm cancellation and refund')+'</form></details>':''))+
 section('accounts',p.users.map(u=>'<details><summary>'+esc(u.display_name)+' · '+esc(u.role)+'</summary><p>'+esc(u.email)+'</p>'+(u.id===s.user.id?'Current administrator':'<form class="stack" data-account="'+u.id+'"><div class="grid3">'+select('Role','role',['passenger','staff','admin'].map(x=>[x,x]),u.role)+select('Demo workflow','can_demo',[[1,'Allowed'],[0,'Restricted']],Number(u.can_demo))+select('Account','enabled',[[1,'Enabled'],[0,'Disabled']],Number(u.enabled))+'</div>'+submit('Save permissions')+'</form>')+'</details>').join(''))+
 section('history','<p class="sub">Latest 100 recorded actions</p>'+table(['Time (IST)','Actor','Action','Outcome','Reason'],p.actions.map(r=>[r.recorded.slice(0,19).replace('T',' '),r.display_name,r.kind,r.outcome,r.reason]))+(s.user.can_demo?'<a class="btn" href="/database-demo" target="_blank" rel="noopener">Database workflow</a>':''))+'</div></div>';
}
export async function form(id,f){
 const p=data(f);
 if(id==='airport'){await api('admin/airport',p);await admin();document.querySelector('#alert').textContent='Airport saved.'}
 if(id==='adminCancel'){const r=await api('admin/cancel-reservation',p);notify();main.innerHTML=result(r)+btn('Return to administration','admin')}
 if(id==='withdraw'){const r=await api('admin/withdraw',p);notify();main.innerHTML=result(r)+btn('Return to administration','admin')}
 if(id==='schedule'){p.crew=[...f.elements.crew.selectedOptions].map(o=>o.value);const r=await api('schedule',p);notify();main.innerHTML=result(r)+'<div class="actions">'+btn('Return to operations','ops')+'</div>'}
 if(id==='plane'||id==='crew'){await api('fleet/'+id,p);await operations();document.querySelector('#alert').textContent='Saved.'}
 if(f.dataset.account){await api('admin',{id:f.dataset.account,role:p.role,enabled:p.enabled==='1',can_demo:p.can_demo==='1'});await admin()}
}
