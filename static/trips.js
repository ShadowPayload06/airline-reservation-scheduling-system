import {main,state,api,esc,money,hh,time,btn,title} from './lib.js';
const groups=['Upcoming','Completed','Cancelled'];
const modes={'one-way':'One way','round-trip':'Round trip','multi-city':'Multi-city'};
let trips=[],filter='Upcoming';
const icon=id=>'<svg class="icon" aria-hidden="true"><use href="/static/icons.svg#'+id+'"></use></svg>';
const cities=()=>new Map(state.airports.map(a=>[a.code,a.city]));
const amount=(list,k)=>list.reduce((sum,x)=>sum+Number(x[k]||0),0);
function category(list){
 if(list.every(l=>l.status==='Cancelled'))return 'Cancelled';
 return list.filter(l=>l.status!=='Cancelled').every(l=>Date.parse(l.arrival)<=Date.now())?'Completed':'Upcoming';
}
function status(list){
 const name=category(list);
 if(list.some(l=>l.status==='Cancelled')&&name!=='Cancelled')return '<span class="statechip canceled">Partially cancelled</span>';
 if(name==='Cancelled')return '<span class="statechip canceled">Cancelled</span>'+(amount(list,'refunded')?'<span class="statechip refunded">Refunded</span>':'');
 return '<span class="statechip '+(name==='Completed'?'completed':'confirmed')+'">'+(name==='Completed'?'Completed':Date.parse(list[0].departure)<Date.now()?'In progress':'Confirmed')+'</span>';
}
export async function bookings(){
 if(!state.airports.length)state.airports=(await api('home')).airports;
 const p=await api('bookings');state.bookings=p.rows;
 const entries=new Map();
 for(const b of p.rows){const ref=b.trip_ref||b.ref;if(!entries.has(ref))entries.set(ref,[]);entries.get(ref).push(b)}
 trips=[...entries].map(([ref,items])=>({ref,items:items.sort((a,b)=>Date.parse(a.departure)-Date.parse(b.departure))}));
 filter=groups.find(k=>trips.some(t=>category(t.items)===k))||'Upcoming';
 renderTrips();
}
function passengerList(b){
 return b.passengers.length?'<ul class="manifest">'+b.passengers.map(p=>'<li><span>'+esc(p.first_name+' '+p.last_name)+' · '+esc(p.category)+'</span><b>'+esc(p.seat)+'</b></li>').join('')+'</ul>':'<p class="sub">Passenger names were not recorded for this booking.</p>';
}
function legPanel(b,i,count){
 const city=cities(),minutes=Math.round((Date.parse(b.arrival)-Date.parse(b.departure))/60000);
 return '<div class="tripleg"><div class="legdate"><strong>'+esc(b.number)+'</strong><small>'+esc(time(b.departure).split(',')[0])+'</small>'+(count>1?'<small>Leg '+(i+1)+' of '+count+'</small>':'')+'</div>'+
 '<div class="endpoint"><strong>'+hh(b.departure)+'</strong><span>'+esc(b.origin)+' · '+esc(city.get(b.origin))+'</span></div>'+
 '<div class="legduration"><span>'+Math.floor(minutes/60)+'h '+(minutes%60)+'m</span><div class="airlinepath">'+icon('plane')+'</div></div>'+
 '<div class="endpoint"><strong>'+hh(b.arrival)+'</strong><span>'+esc(b.destination)+' · '+esc(city.get(b.destination))+'</span></div>'+
 '<div class="legdetails"><span>'+esc(b.status)+' · '+esc(b.cabin)+' · '+esc(b.seats.join(', '))+'</span><strong>'+money(b.total)+'</strong></div></div>';
}
function tripCard(t){
 const first=t.items[0],last=t.items.at(-1),city=cities(),type=modes[first.trip_mode]||'One way';
 const route=first.trip_mode==='round-trip'?city.get(first.origin)+' ⇄ '+city.get(first.destination):
 [city.get(first.origin),...t.items.map(x=>city.get(x.destination))].join(' → ');
 const pax=first.seats.length,remaining=t.items.filter(l=>l.status==='Confirmed'),canCancel=remaining.length>0&&remaining.every(l=>Date.parse(l.departure)>Date.now());
 return '<article class="tripcard ticket"><header class="triphead"><div><div class="triptype">'+icon('bag')+esc(type)+' · '+t.items.length+' '+(t.items.length===1?'flight':'flights')+'</div><h2>'+esc(route)+'</h2></div><div class="chips">'+status(t.items)+'</div></header>'+
 t.items.map((b,i)=>legPanel(b,i,t.items.length)).join('')+
 '<div class="tripfoot"><div><div class="traveller">'+icon('person')+(first.passengers.length?first.passengers.map(p=>esc(p.first_name+' '+p.last_name)).join(', '):'Passenger names unavailable')+' · '+pax+' '+(pax===1?'traveller':'travellers')+'</div><span class="uuid refline">'+esc(t.ref)+'</span></div><div class="tripprice"><span>Trip total</span><strong>'+money(amount(t.items,'total'))+'</strong></div></div>'+
 '<details class="tripmore"><summary>View booking details</summary>'+t.items.map(b=>'<div class="fareline"><b>'+esc(b.number)+'</b><span>Base '+money(b.base)+' · Bags '+money(b.baggage)+' · Discount '+money(b.discount)+'</span><span class="uuid">'+esc(b.ref)+'</span></div><p class="sub">Payment received · '+esc(b.method)+' · '+esc(time(b.paid_at))+'</p>'+passengerList(b)+b.notices.map(n=>'<p class="sub">'+esc(n)+'</p>').join('')).join('')+
 (amount(t.items,'refunded')?'<strong>Simulated refund issued · '+money(amount(t.items,'refunded'))+'</strong>':'')+'</details><div class="tripactions">'+btn('View invoice','invoice:'+t.ref)+(canCancel?btn('Cancel booking','askcancel:'+t.ref):'')+'</div></article>';
}
function renderTrips(){
 const matches=trips.filter(t=>category(t.items)===filter);
 main.innerHTML='<div class="managehead">'+title('Passenger account','My bookings')+btn('Find flights','newSearch')+'</div><div class="tripfilters" aria-label="Booking status">'+groups.map(k=>'<button data-act="tripFilter:'+k+'" aria-pressed="'+(k===filter)+'">'+k+' <span>'+trips.filter(t=>category(t.items)===k).length+'</span></button>').join('')+'</div>'+
 '<div class="triplist">'+(matches.length?matches.map(tripCard).join(''):'<section class="card"><h2>No '+filter.toLowerCase()+' trips</h2><div class="actions">'+btn('Find flights','newSearch')+'</div></section>')+'</div>';
}
export function filterTrips(value){if(groups.includes(value)){filter=value;renderTrips()}}
export function invoice(ref){
 const t=trips.find(x=>x.ref===ref);if(!t)throw Error('Open the invoice from My bookings.');
 const lines=t.items.map((b,i)=>'<tr><th>'+esc(b.number)+'<small>'+esc(b.origin)+' → '+esc(b.destination)+'</small></th><td>'+money(b.base)+'</td><td>'+money(b.baggage)+'</td><td>'+money(b.discount)+'</td><td>'+money(b.total)+'</td></tr>').join('');
 main.innerHTML=title('Passenger receipt','Trip invoice')+'<article class="card invoicepanel"><div class="spread"><strong>AIRLINE</strong><span class="statechip completed">Not valid for travel</span></div><h2 class="topspace">'+esc(modes[t.items[0].trip_mode]||'One way')+'</h2><p class="uuid">'+esc(ref)+'</p><p>Simulated payment · '+esc(time(t.items[0].paid_at))+' IST</p><table class="invoicetable topspace"><thead><tr><th>Flight</th><th>Base</th><th>Bags</th><th>Discount</th><th>Paid</th></tr></thead><tbody>'+lines+'</tbody></table><div class="spread ruleline"><strong>Total paid</strong><strong>'+money(amount(t.items,'total'))+'</strong></div>'+
 (amount(t.items,'refunded')?'<div class="spread"><span>Simulated refund issued</span><strong>'+money(amount(t.items,'refunded'))+'</strong></div>':'')+
 t.items.map(b=>'<h3>'+esc(b.number)+' · '+esc(b.cabin)+'</h3>'+passengerList(b)).join('')+'<div class="actions">'+btn('Print / save PDF','print')+btn('Back to bookings','returnTrips')+'</div><div class="downloads">'+t.items.map(b=>'<span>'+esc(b.number)+' · <a href="/api/ticket/'+b.ref+'/xml">XML e-ticket</a> · <a href="/api/ticket/'+b.ref+'/json">JSON e-ticket</a></span>').join('')+'</div></article>';
}
export function returnTrips(){renderTrips()}
