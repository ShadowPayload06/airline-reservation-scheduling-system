import {bookings,invoice,filterTrips,returnTrips} from './trips.js';
export {bookings};
import {main,state as s,api,esc,money,hh,time,btn,select,input,submit,data,title,result,notify,alertUser} from './lib.js';

const modes=[['one-way','One way'],['round-trip','Round trip'],['multi-city','Multi-city']];
const names=()=>new Map(s.airports.map(a=>[a.code,a.city]));
const pretty=a=>a.code+' · '+a.city;
const airportCode=v=>{
 const query=v.trim().toLowerCase();
 const hit=s.airports.find(a=>[a.code,a.name,a.city,pretty(a)].some(t=>t.toLowerCase()===query));
 if(!hit)throw Error('Choose an airport name, city or IATA code from the list.');
 return hit.code;
};
const airportField = (label,n,v) => {
    const airport = s.airports.find(a => a.code === v);
    const value = airport ? pretty(airport) : v;

    return `
        <div class="airport-field">
            <label class="field">
                ${esc(label)}
                <input
                    type="text"
                    name="${esc(n)}"
                    value="${esc(value)}"
                    class="airport-input"
                    placeholder="Search city or airport"
                    autocomplete="off"
                    required
                >
            </label>
            <div class="airport-dropdown" hidden></div>
        </div>
    `;
};
function showAirportSuggestions(el, showAll = false){

    const dropdown = el.closest('.airport-field')
        .querySelector('.airport-dropdown');

    const query = showAll ? '' : el.value.trim().toLowerCase();

    const matches = s.airports.filter(a =>
        a.city.toLowerCase().includes(query) ||
        a.code.toLowerCase().includes(query) ||
        a.name.toLowerCase().includes(query) ||
        pretty(a).toLowerCase().includes(query)
    );

    dropdown.innerHTML = matches.map(a => `
        <button type="button"
                class="airport-option"
                data-airport="${esc(a.code)}">
            <div>
                <strong>${esc(a.city)}</strong>
                <small>${esc(a.name)}</small>
            </div>
            <span>${esc(a.code)}</span>
        </button>
    `).join('') || '<p class="airport-empty">No matching airports</p>';

    dropdown.hidden = false;
}
// Close all airport dropdowns
function closeAirportDropdowns(){
    document.querySelectorAll('.airport-dropdown')
        .forEach(d => d.hidden = true);
}

// Display all airports when clicking an input
document.addEventListener('click', e => {
    if(e.target.matches('.airport-input')){
        closeAirportDropdowns();
        showAirportSuggestions(e.target, true);
    }
});

// Filter airports while typing
document.addEventListener('input', e => {
    if(e.target.matches('.airport-input')){
        showAirportSuggestions(e.target);
    }
});
// Handle airport selection
document.addEventListener('click', e => {

    const option = e.target.closest('.airport-option');

    if(option){

        const airport = s.airports.find(
            a => a.code === option.dataset.airport
        );

        if(!airport) return;

        const field = option.closest('.airport-field');
        const input = field.querySelector('.airport-input');

        input.value = pretty(airport);
        input.dispatchEvent(new Event('change',{bubbles:true}));

        closeAirportDropdowns();

        return;
    }

    // Close dropdown when clicking outside
    if(!e.target.closest('.airport-field')){
        closeAirportDropdowns();
    }
});
const leg=(from='',to='',date='')=>({origin:from,destination:to,date,flight:null,seats:[],bags:0});
let mode='one-way',legs=[],active=0,compared=[],rows=[],stage='home',completed=false,key='',quotes=[],lastResult=null;
let departureFilter='any',priceFilter='any';
let calendarSource='home';
let month='',originMap='',mapRows=[];
const current=()=>legs[active];
const routeText=l=>l.origin+' → '+l.destination;
const datestr=d=>new Intl.DateTimeFormat('en-IN',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}).format(new Date(d+'T00:00:00Z'));
function page(name,record=true){
 stage=name;
 if(record && history.state?.flightStep!==name)history.pushState({flightStep:name,leg:active},'','#'+name);
 window.scrollTo(0,0);
}
export function clearTrip(){people=[];contact='';legs=[];mode='one-way';key='';completed=false;lastResult=null;compared=[];quotes=[];active=0}
function invalidate(i){people=[];legs.slice(i).forEach(l=>{l.flight=null;l.seats=[];l.bags=0});key='';completed=false;quotes=[]}
function syncSearch(){
 const f=document.getElementById('search');if(!f)return;
 const v=data(f);
 if(s.search.travellers!==v.travellers || s.search.cabin!==v.cabin)invalidate(0);
 Object.assign(s.search,{travellers:v.travellers,cabin:v.cabin});
 legs.forEach((l,i)=>{
   let orig=i===1&&mode==='round-trip'?legs[0].destination:v['from'+i];
   let dest=i===1&&mode==='round-trip'?legs[0].origin:v['to'+i];
   const resolve=x=>{try{return airportCode(x||'')}catch{return x||''}};
   const changes=[resolve(orig),resolve(dest),v['day'+i]];
   if(l.origin!==changes[0] || l.destination!==changes[1] || l.date!==changes[2])invalidate(i);
   [l.origin,l.destination,l.date]=changes;
 });
}
let people=[],contact='';
let adults = 1;
let children = 0;

function travellerSelector(){

    return `
        <div class="traveller-field">

            <input type="hidden"
                   name="travellers"
                   value="${adults + children}">

            <button type="button" id="travellerToggle"
                    class="btn">
                ${adults + children} Traveller(s) ▾
            </button>

            <div class="traveller-popup" hidden>

                <div class="passenger-row">
                    <div>
                        <strong>Adults</strong>
                        <small>Age 12 and above</small>
                    </div>

                    <button type="button" data-passenger="adult-minus">−</button>
                    <span id="adultCount">${adults}</span>
                    <button type="button" data-passenger="adult-plus">+</button>
                </div>

                <div class="passenger-row">
                    <div>
                        <strong>Children</strong>
                        <small>Aged 2–11</small>
                    </div>

                    <button type="button" data-passenger="child-minus">−</button>
                    <span id="childCount">${children}</span>
                    <button type="button" data-passenger="child-plus">+</button>
                </div>

                <button type="button" id="travellerDone"
                        class="btn primary">
                    Done
                </button>

            </div>
        </div>
    `;
}
// Handle traveller selection
document.addEventListener('click', e => {

    const field = e.target.closest('.traveller-field');

    // Close popup when clicking outside
    if(!field){
        document.querySelectorAll('.traveller-popup')
            .forEach(p => p.hidden = true);
        return;
    }

    const popup = field.querySelector('.traveller-popup');

    // Open or close the popup
    if(e.target.closest('#travellerToggle')){
        popup.hidden = !popup.hidden;
        return;
    }

    // Handle plus and minus buttons
    const action = e.target.dataset.passenger;

    let a=Number(field.querySelector('#adultCount').textContent),c=Number(field.querySelector('#childCount').textContent);
    if(action==='adult-plus' && a+c<6)a++;
    if(action==='adult-minus' && a>1)a--;
    if(action==='child-plus' && a+c<6)c++;
    if(action==='child-minus' && c>0)c--;
    field.querySelector('#adultCount').textContent=a;
    field.querySelector('#childCount').textContent=c;
    if(field.closest('#search')){adults=a;children=c}
    const total=a+c;
    field.querySelector('input[name="travellers"]').value = total;

    field.querySelector('#travellerToggle').textContent =
        total + ' Traveller(s) ▾';

    if(action && field.closest('#search')){invalidate(0);searchChanged()}
    // Close popup after confirmation
    if(e.target.closest('#travellerDone')){
        popup.hidden = true;
    }
});
function choice(name, items, value) {
 return '<div class="trip-type-field"><input type="hidden" name="'+name+'" value="'+esc(value)+'"><button type="button" class="choice-toggle" aria-expanded="false">'+esc(items.find(([v])=>v===value)[1])+' ▾</button><div class="trip-type-popup" hidden>'+items.map(([v,label])=>'<button type="button" class="trip-type-option" data-act="'+name+':'+v+'" aria-pressed="'+(v===value)+'">'+esc(label)+'</button>').join('')+'</div></div>';
}
document.addEventListener('click',e=>{
 const toggle=e.target.closest('.choice-toggle');
 document.querySelectorAll('.choice-toggle').forEach(b=>{
   const open=b===toggle && b.nextElementSibling.hidden;
   b.nextElementSibling.hidden=!open;b.setAttribute('aria-expanded',open);
 });
});
function searchChanged() {
 const form=document.querySelector('#search');
 if(!form)return;
 syncSearch();
 if(stage==='home' && document.querySelector('#discovery'))document.querySelector('#discovery').innerHTML=btn('Explore destinations','explore');
 if(stage==='results'){
   active=0;compared=[];rows=[];
   document.querySelectorAll('.gf-summary-row,.gf-filter-controls,.gf-filter-row,.gf-headline').forEach(n=>n.hidden=true);
   document.querySelector('.gf-results-list').innerHTML='<p class="notice">Search again to see flights for these choices.</p>';
 }
}
document.addEventListener('input',e=>{if(e.target.closest('#search'))searchChanged()});
document.addEventListener('change',e=>{if(e.target.closest('#search'))searchChanged()});
function redrawSearch(){
 document.querySelector('#search').closest('section').outerHTML=searchCard();
 searchChanged();
}
function searchCard(){
 const modeButtons=choice('mode',modes,mode);
 const lines=legs.map((l,i)=>mode==='round-trip'&&i===1?'<div class="return">'+input('Return date','day1',l.date,'date')+'</div>':
 '<div class="routefields">'+airportField(i?'From · flight '+(i+1):'From','from'+i,l.origin)+'<button type="button" class="swap" data-act="swap:'+i+'" aria-label="Swap airports">⇄</button>'+airportField(i?'To · flight '+(i+1):'To','to'+i,l.destination)+input(i?'Date · flight '+(i+1):'Departure','day'+i,l.date,'date')+'</div>').join('');
 return '<section class="searchcard"><form id="search"><datalist id="airports">'+s.airports.map(a=>'<option value="'+esc(pretty(a))+'">'+esc(a.name)+'</option>').join('')+
 '</datalist><div class="searchtools"><div class="tripmodes" aria-label="Trip type">'+modeButtons+'</div>'+travellerSelector()+choice('cabin',[['Economy','Economy'],['Business','Business']],s.search.cabin)+'</div>'+lines+
 '<div class="searchactions"><div class="row">'+btn('Fare calendar','calendar')+(mode==='multi-city'&&legs.length<4?btn('Add flight','addLeg'):'')+(mode==='multi-city'&&legs.length>2?btn('Remove last flight','removeLeg'):'')+'</div>'+submit('Search flights')+'</div></form></section>';
}
export async function home(record=true){
 const h=await api('home');s.airports=h.airports;
 if(!legs.length)legs=[leg(h.default?.origin||'',h.default?.destination||'',h.default?.day||'')];
 if(completed){invalidate(0);lastResult=null}
 const offers=s.airports.some(a=>a.code===legs[0].origin)?await api('discover?'+new URLSearchParams({origin:airportCode(legs[0].origin),cabin:s.search.cabin,travellers:s.search.travellers})):{rows:[]};
 page('home',record);main.innerHTML='<section class="sky"><h1>Flights</h1></section>'+searchCard()+'<section id="discovery" class="topspace"></section>';
 const picks=cheapestDest(offers.rows).slice(0,4);
 document.querySelector('#discovery').innerHTML='<div class="sectionhead"><h2>Explore from '+esc(names().get(legs[0].origin)||legs[0].origin)+'</h2>'+btn('Open map','explore')+'</div><div class="destinations">'+picks.map(p=>'<button class="dest" data-act="pick:'+p.id+'"><span>'+esc(names().get(p.destination))+'</span><strong>'+money(p.total)+'</strong><small>'+datestr(p.day)+'</small></button>').join('')+'</div>';
 mapRows=offers.rows;
}
function cheapestDest(list){const best=new Map();for(const f of list){if(!best.has(f.destination)||best.get(f.destination).total>f.total)best.set(f.destination,f)}return [...best.values()].sort((a,b)=>a.total-b.total)}
let exploreFilters={}, geoPromise;
async function explore(record=true){
    syncSearch();
    if(!s.airports.length)s.airports=(await api('home')).airports;
    originMap=originMap||legs[0]?.origin||s.airports[0]?.code;
    page('explore',record);
    const x=exploreFilters;
    const params=new URLSearchParams({origin:originMap,cabin:s.search.cabin,travellers:s.search.travellers});
    if(x.destination)params.set('destination',x.destination);
    let flights=(await api('discover?'+params)).rows;
    if(x.date)flights=flights.filter(f=>f.day===x.date);
    if(x.mode==='round-trip'){
      const returns=(await api('discover?'+new URLSearchParams({destination:originMap,cabin:s.search.cabin,travellers:s.search.travellers}))).rows;
      flights=flights.flatMap(f=>{
        const back=returns.filter(r=>r.origin===f.destination && Date.parse(r.departure)>Date.parse(f.arrival) && (!x.returnDate||r.day===x.returnDate)).sort((a,b)=>a.total-b.total)[0];
        return back?[{...f,total:Number(f.total)+Number(back.total),returnDate:back.day}]:[];
      });
    }
    mapRows=flights.filter(f=>!x.maxFare||f.total<=Number(x.maxFare));
    const cities=cheapestDest(mapRows);
    const airports=s.airports.map(a=>[a.code,pretty(a)]);
    main.innerHTML='<section class="explore-layout"><aside class="explore-side"><h1>Explore destinations</h1><form id="mapFilters" class="stack">'+
       select('Departure airport','origin',airports,originMap)+select('Destination','destination',[['','Anywhere'],...airports],x.destination)+
       select('Trip type','mode',modes,x.mode||'one-way')+travellerSelector()+select('Class','cabin',[['Economy','Economy'],['Business','Business']],s.search.cabin)+
       '<label class="field">Departure date<input type="date" name="date" value="'+esc(x.date)+'"></label><label class="field" '+(x.mode==='round-trip'?'':'hidden')+'>Return date<input type="date" name="returnDate" value="'+esc(x.returnDate)+'"></label>'+
       '<label class="field">Maximum fare (₹)<input name="maxFare" type="number" min="1" value="'+esc(x.maxFare)+'"></label>'+submit('Update map')+'</form>'+
       '<h2>Destinations</h2><p class="sub">'+(x.mode==='round-trip'?'Return trip total':'First flight total')+' · '+esc(s.search.cabin)+' · '+esc(s.search.travellers)+' traveller(s)</p><div class="stack">'+
       (cities.map(f=>'<button class="dest" data-act="pick:'+f.id+'"><span>'+esc(names().get(f.destination))+' · '+esc(f.destination)+'</span><strong>'+money(f.total)+'</strong><small>'+datestr(f.day)+(f.returnDate?' – '+datestr(f.returnDate):'')+'</small></button>').join('')||'<p>No available destinations match these filters.</p>')+
       '</div></aside><div class="map-frame"><div id="flightMap" class="exploremap"></div><button type="button" class="btn map-reset">Fit destinations</button></div></section>';
    // Initialize Leaflet
    const map = L.map('flightMap',{
        minZoom: 3,
        maxZoom: 10,
        scrollWheelZoom: true
    }).setView([22.5,79],5);

    map.getContainer().style.backgroundColor = '#dcecf7';

    // Load offline geographical data
    const geo = await (geoPromise ||= fetch(
        '/static/leaflet/countries.geojson'
    ).then(res => {
        if(!res.ok) throw Error('Map data unavailable');
        return res.json();
    }).catch(err=>{geoPromise=null;throw err}));

    L.geoJSON(geo,{
        style: {
            color: '#9fb5a5',
            weight: 1,
            fillColor: '#d6e6ce',
            fillOpacity: 1
        },
        interactive: false
    }).addTo(map);

    const labels=L.layerGroup().addTo(map);
    const drawLabels=()=>{
      labels.clearLayers();
      if(map.getZoom()>7)return;
      for(const feature of geo.features){
        const p=feature.properties,point=[p.LABEL_Y,p.LABEL_X];
        if(!point.every(Number.isFinite)||!map.getBounds().contains(point))continue;
        L.marker(point,{interactive:false,keyboard:false,icon:L.divIcon({className:'country-label',html:esc(p.NAME),iconSize:[100,18],iconAnchor:[50,9]})}).addTo(labels);
      }
    };
    map.on('moveend zoomend',drawLabels);
    // Find departure airport
    const origin = s.airports.find(
        a => a.code === originMap
    );

    if(!origin) return;

    const start = [
        Number(origin.lat),
        Number(origin.lon)
    ];

    // Departure marker
    L.circleMarker(start,{
        radius: 8,
        color: '#123543',
        fillColor: '#123543',
        fillOpacity: 1
    })
    .bindTooltip(esc(origin.code),{
        permanent: true,
        direction: 'bottom'
    })
    .addTo(map);

    const bounds = [start];

    // Destination markers and flight routes
    cities.forEach(f => {

        const airport = s.airports.find(
            a => a.code === f.destination
        );

        if(!airport) return;

        const destination = [
            Number(airport.lat),
            Number(airport.lon)
        ];

        bounds.push(destination);

        // Calculate the curve control point
const midLat = (start[0] + destination[0]) / 2;
const midLon = (start[1] + destination[1]) / 2;

const dLat = destination[0] - start[0];
const dLon = destination[1] - start[1];

const controlLat = midLat - dLon * 0.15;
const controlLon = midLon + dLat * 0.15;

const curvePoints = [];

// Generate a smooth curved flight path
for(let i = 0; i <= 60; i++){

    const t = i / 60;

    const lat =
        (1-t)**2 * start[0] +
        2*(1-t)*t * controlLat +
        t**2 * destination[0];

    const lon =
        (1-t)**2 * start[1] +
        2*(1-t)*t * controlLon +
        t**2 * destination[1];

    curvePoints.push([lat,lon]);
}

// Draw the curved flight route
L.polyline(curvePoints,{
    color: '#2878b5',
    weight: 2,
    dashArray: '7,6',
    opacity: 0.8
}).addTo(map);

        L.circleMarker(destination,{
            radius: 7,
            color: '#ffffff',
            weight: 2,
            fillColor: '#156b9e',
            fillOpacity: 1
        })
        .bindTooltip(
            esc(airport.city) + ' · ' +
            money(f.total),
            {
                permanent: true,
                direction: 'auto'
            }
        )
        .on('click',()=>openDestination(f).catch(err=>alertUser(err.message)))
        .addTo(map);

    });

    map.invalidateSize();

    const fit=()=>bounds.length>1?map.fitBounds(bounds,{padding:[48,48],maxZoom:6}):map.setView(start,6);
    fit();drawLabels();document.querySelector('.map-reset').onclick=fit;
    // At small scales keep the clearest fare labels. Every marker stays selectable.
    const declutter=()=>{
      const used=[];
      map.eachLayer(layer=>{
        const tip=layer.getTooltip?.()?.getElement();
        if(!tip)return;
        tip.hidden=false;
        const r=tip.getBoundingClientRect();
        if(used.some(p=>r.left<p.right && r.right>p.left && r.top<p.bottom && r.bottom>p.top))tip.hidden=true;else used.push(r);
      });
    };
    map.on('zoomend moveend',declutter);requestAnimationFrame(declutter);
}
async function openDestination(f){
 if(!f)return;
 s.search.sort='best';priceFilter='any';departureFilter='any';
 const type=stage==='explore'?exploreFilters.mode:'one-way';
 clearTrip();mode=type||'one-way';legs=[leg(f.origin,f.destination,f.day)];
 if(mode==='round-trip')legs.push(leg(f.destination,f.origin,f.returnDate));
 if(mode==='multi-city'){legs.push(leg(f.destination,'',f.day));return home()}
 return results();
}
async function calendar(record=true){
 syncSearch();const l=legs[0];const from=airportCode(l.origin),to=airportCode(l.destination);
 const fares=await api('discover?'+new URLSearchParams({origin:from,destination:to,cabin:s.search.cabin,travellers:s.search.travellers}));
 const best=new Map();for(const f of fares.rows){best.set(f.day,Math.min(best.get(f.day)??Infinity,f.total))}
 month=month||l.date?.slice(0,7)||fares.rows[0]?.day.slice(0,7)||new Date().toISOString().slice(0,7);
 const [y,m]=month.split('-').map(Number),count=new Date(Date.UTC(y,m,0)).getUTCDate(),first=(new Date(Date.UTC(y,m-1,1)).getUTCDay()+6)%7;
 page('calendar',record);
 main.innerHTML=title('Fare calendar',names().get(from)+' to '+names().get(to),'Lowest available total for your selected cabin and travellers.')+'<section class="panel"><div class="sectionhead">'+btn('Previous month','month:-1')+'<h2>'+new Intl.DateTimeFormat('en-IN',{month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(Date.UTC(y,m-1,1)))+'</h2>'+btn('Next month','month:1')+'</div><div class="calendar">'+['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map(x=>'<strong>'+x+'</strong>').join('')+'<i></i>'.repeat(first)+Array.from({length:count},(_,i)=>{const day=month+'-'+String(i+1).padStart(2,'0');return '<button data-act="day:'+day+'" '+(best.has(day)?'':'disabled')+'><b>'+(i+1)+'</b><small>'+(best.has(day)?money(best.get(day)):'—')+'</small></button>'}).join('')+'</div></section><div class="actions">'+btn('Back to search','backSearch')+'</div>';
}
let resultCache=[];
async function results(record=true, reuse=false){
    const l=current();
    const res = reuse ? {rows:resultCache} : await api('search?' + new URLSearchParams({
    ...s.search,
    sort: s.search.sort === 'best' ? 'departure' : s.search.sort,
    origin: l.origin,
    destination: l.destination,
    date: l.date
}));
    resultCache=res.rows;
    const available=res.rows.filter(f=>!active||new Date(f.departure)>new Date(legs[active-1].flight.arrival));
    const fares=[...new Set(available.map(f=>f.total))].sort((a,b)=>a-b);

    if(priceFilter!=='any'&&!fares.includes(+priceFilter))priceFilter='any';

    rows=available.filter(f=>
        (priceFilter==='any'||f.total<=+priceFilter) &&
        (departureFilter==='any'||(departureFilter==='am')===(+hh(f.departure).slice(0,2)<12))
    );

// Best values one hour saved at INR 2400 per traveller.
const score=f=>Number(f.total)+f.minutes*40*Number(s.search.travellers);
const bestOrder=(a,b)=>score(a)-score(b)||a.total-b.total||a.id-b.id;
const orders={best:bestOrder,fare:(a,b)=>a.total-b.total||a.minutes-b.minutes,
              departure:(a,b)=>Date.parse(a.departure)-Date.parse(b.departure),duration:(a,b)=>a.minutes-b.minutes};
rows.sort(orders[s.search.sort]||bestOrder);
compared=compared.filter(id=>rows.some(f=>f.id===id));
    page('results',record);

    const tripLabel =
        mode==='round-trip' ? 'Round trip' :
        mode==='multi-city' ? 'Multi-city' :
        'One way';

    const cheapest = rows.length
    ? Math.min(...rows.map(f => Number(f.total)))
    : 0;

const bestFlight = [...rows].sort(bestOrder)[0];
const bestFare = bestFlight ? bestFlight.total : 0;
    const heading=(active?'Flight '+(active+1)+' of '+legs.length+' · ':'')+(names().get(l.origin)||l.origin)+' to '+(names().get(l.destination)||l.destination);

    const formatDuration = mins => {
        const h = Math.floor(mins/60);
        const m = mins%60;
        return h+' hr '+m+' min';
    };

    main.innerHTML =
        '<section class="gf-page">' +

            '<div class="gf-search-shell">' +
            
                searchCard() +

                '<div class="gf-filter-row">' +
                    (active ? btn('Previous flight','prevLeg') : '') +
                    btn('Compare flights','compare') +
                '</div>' +

                '<div class="gf-filter-controls">' +
        select('Sort by','sort',[
    	 ['best','Best flights'],
    	 ['fare','Lowest price'],   
   	  ['departure','Departure time'],
   	  ['duration','Shortest duration']
                    ],s.search.sort) +

                    select('Departure time','departFilter',[
                        ['any','Any time'],
                        ['am','Before noon'],
                        ['pm','Noon or later']
                    ],departureFilter) +

                    select('Maximum fare','priceFilter',[
                        ['any','Any fare'],
                        ...fares.map(v=>[v,money(v)])
                    ],priceFilter) +
                '</div>' +
            '</div>' +

            '<div class="gf-summary-row">' +
                [['best','Best','Price and duration',bestFare],['fare','Cheapest','Lowest total fare',cheapest]].map(([sort,label,explanation,fare])=>
                '<button type="button" data-act="'+(sort==='best'?'bestSort':'cheapSort')+'" aria-pressed="'+(s.search.sort===sort)+'"><b>'+label+'</b> '+(rows.length?money(fare):'—')+'<small>'+explanation+'</small></button>').join('')+
            '</div>' +
            '<div class="gf-headline">' +
                '<h2>'+esc(heading)+'</h2>' +
                '<p>'+rows.length+' matching flight(s) · '+esc(tripLabel)+' · '+esc(s.search.cabin)+'</p>' +
            '</div>' +

            '<div class="gf-results-list">' +
                (
                    rows.map(f =>
                        '<article class="gf-flight-card">' +

                            '<div class="gf-col airline">' +
                                '<div class="gf-plane-icon">✈</div>' +
                                '<div>' +
                                    '<strong>'+esc(f.number)+'</strong>' +
                                    '<div class="sub">'+esc(f.model)+'</div>' +
                                '</div>' +
                            '</div>' +

                            '<div class="gf-col times">' +
                                '<strong class="big">'+hh(f.departure)+' – '+hh(f.arrival)+'</strong>' +
                                '<div class="sub">'+esc(routeText(l))+'</div>' +
                            '</div>' +

                            '<div class="gf-col duration">' +
                                '<strong>'+formatDuration(f.minutes)+'</strong>' +
                                '<div class="sub">Scheduled duration</div>' +
                            '</div>' +

                            '<div class="gf-col seats">' +
                                '<strong>'+f.available+'</strong>' +
                                '<div class="sub">Seats available</div>' +
                            '</div>' +

                            '<div class="gf-col price">' +
                                '<strong class="fare">'+money(f.total)+'</strong>' +
                                '<div class="sub">Total fare</div>' +
                            '</div>' +

                            '<div class="gf-col actions">' +
                                btn('Choose seats','flight:'+f.id,true) +
                                '<label class="comparecheck">' +
                                    '<input type="checkbox" name="compare" value="'+f.id+'" '+(compared.includes(f.id)?'checked':'')+'> Compare' +
                                '</label>' +
                            '</div>' +

                        '</article>'
                    ).join('') ||
                    '<p class="notice">No flights match this search. Change the route, date or filters.</p>'
                ) +
            '</div>' +
        '</section>';
}
function compare(record=true){
 if(compared.length<2)throw Error('Select at least two flights to compare.');page('compare',record);
 main.innerHTML=title('Flight comparison','Compare your flights')+'<div class="grid3 topspace">'+rows.filter(f=>compared.includes(f.id)).map(f=>'<article class="card stack"><h2>'+esc(f.number)+'</h2><strong class="big">'+money(f.total)+'</strong><p>'+hh(f.departure)+' → '+hh(f.arrival)+' IST<br>'+f.minutes+' min · Nonstop<br>'+esc(f.model)+'<br>'+f.available+' seats available</p>'+btn('Choose seats','flight:'+f.id,true)+'</article>').join('')+'</div><div class="actions">'+btn('Back to results','backResults')+'</div>';
}
async function seats(id,record=true){
 const l=current(),f=await api('flights/'+id);
 if(l.flight?.id!==f.flight.id){invalidate(active)}
 l.flight=f.flight;l.seats=l.seats.filter(x=>!f.occupied.includes(x));page('seats',record);
 const business=s.search.cabin==='Business';
 const columns=[];
 for(let r=business?1:3;r<=(business?Math.min(2,f.flight.seat_rows):f.flight.seat_rows);r++){
   const buttons=['A','B','','C','D'].map(letter=>{
     if(!letter)return '<span class="aisle-number">'+r+'</span>';
     const label=r+letter,occupied=f.occupied.includes(label);
     return '<button class="cabin-seat" type="button" aria-label="Seat '+label+(occupied?', occupied':'')+'" aria-pressed="'+l.seats.includes(label)+'" '+(occupied?'disabled':'')+' data-act="seat:'+label+'">'+label+'</button>';
   });
   columns.push('<div class="cabin-column">'+buttons.join('')+'</div>');
 }
 main.innerHTML=title('Flight '+(active+1)+' of '+legs.length,routeText(l),f.flight.number+' · '+f.flight.model)+'<div class="checkout-grid '+(business?'business':'economy')+'"><section class="card cabin-panel"><h2>'+esc(s.search.cabin)+' cabin</h2><p>A and D are window seats. Select one seat for each traveller.</p><div class="seat-key"><span>Available</span><span>Selected</span><span>Occupied</span></div><div class="cabin-scroll" tabindex="0" aria-label="Aircraft cabin, scroll horizontally"><div class="fuselage"><div class="cockpit" aria-label="Cockpit"></div><div class="cabin-interior">'+columns.join('')+'</div></div></div></section>'+
 '<aside class="card summary"><h2>Flight summary</h2>'+timeline(l)+'<p>'+esc(s.search.cabin)+' · '+s.search.travellers+' seats required</p><strong id="chosen" aria-live="polite"></strong>'+select('Extra checked bags','bags',[0,1,2,3,4].map(n=>[n,n]),l.bags)+'<div id="liveFare" aria-live="polite"></div><div class="actions">'+btn('Back to results','backResults')+btn(active<legs.length-1?'Choose next flight':'Traveller details','next',true)+'</div></aside></div>';
 chosen();await updateSeatFare();
}
function timeline(l){
 const f=l.flight,airport=c=>s.airports.find(a=>a.code===c);
 const stop=(code,stamp)=>'<div><b>'+esc(code)+' · '+esc(airport(code)?.city)+'</b><small>'+esc(airport(code)?.name)+' · '+time(stamp)+' IST</small></div>';
 return '<div class="flight-timeline">'+stop(l.origin,f.departure)+stop(l.destination,f.arrival)+'</div><p class="sub">'+esc(f.number)+' · '+esc(f.model)+' · '+Math.round((Date.parse(f.arrival)-Date.parse(f.departure))/60000)+' min</p>';
}
async function updateSeatFare(){
 const target=document.querySelector('#liveFare'),l=current(),bags=l.bags;
 target.textContent='Updating fare…';
 const q=await api('quote/'+l.flight.id+'?'+new URLSearchParams({travellers:s.search.travellers,cabin:s.search.cabin,bags}));
 if(target.isConnected && l.bags===bags)target.innerHTML=bill(q);
}
function chosen(){
 const seats=current().seats;
 document.querySelector('#chosen').textContent=seats.length?seats.join(' · '):'No seats selected';
 document.querySelectorAll('.cabin-seat').forEach(b=>b.setAttribute('aria-pressed',seats.includes(b.dataset.act.split(':')[1])));
}
const bill=q=>'<dl class="bill">'+[['Base fare',q.base],['Extra baggage',q.baggage],['Group discount',-q.discount],['Total',q.total]].map(([k,v])=>'<dt>'+k+'</dt><dd>'+money(v)+'</dd>').join('')+'</dl>';
function travellerStage(record=true){
 if(!legs.length||legs.some(l=>!l.flight||l.seats.length!==+s.search.travellers))throw Error('Choose one seat per traveller on every flight.');
 page('travellers',record);
 const fields=Array.from({length:Number(s.search.travellers)},(_,i)=>{
   const p=people[i]||{},cat=i<adults?'Adult':'Child';
   return '<fieldset class="card stack"><legend>'+cat+' · Traveller '+(i+1)+'</legend>'+
     (s.user?btn('Use my profile','fillProfile:'+i):'')+
     '<div class="grid2">'+input('First and middle name','first_name'+i,p.first_name,'text','maxlength="100"')+input('Last name','last_name'+i,p.last_name,'text','maxlength="100"')+
     select('Gender','gender'+i,[['','Select gender'],...['Male','Female','Other'].map(v=>[v,v])],p.gender)+input('Date of birth','dob'+i,p.dob,'date')+'</div>'+
     legs.map((l,j)=>select(l.flight.number+' · '+routeText(l)+' · seat','assigned'+j+'_'+i,l.seats.map(seat=>[seat,seat]),l.seats[i])).join('')+'</fieldset>';
 });
 main.innerHTML=title('Checkout','Traveller details','Adults are 12 or older. Children are aged 2–11 on each travel date.')+
 '<form class="stack topspace" id="travellers">'+fields.join('')+'<section class="card">'+input('Booking contact email','contact',contact||s.user?.email,'email','maxlength="180"')+'</section><div class="actions">'+btn('Edit seats','editSeat:0')+submit('Review itinerary')+'</div></form>';
}
function saveTravellers(form){
 const v=data(form);
 const next=Array.from({length:Number(s.search.travellers)},(_,i)=>{
   const category=i<adults?'Adult':'Child';
   const dob=v['dob'+i],first=v['first_name'+i].trim(),last=v['last_name'+i].trim();
   if(!first||!last||!v['gender'+i]||!dob)throw Error('Complete every traveller’s personal information.');
   for(const l of legs){
     const day=l.flight.departure.slice(0,10);
     const age=Number(day.slice(0,4))-Number(dob.slice(0,4))-(day.slice(5)<dob.slice(5)?1:0);
     if(age<2||(category==='Adult')!==(age>=12))throw Error('Check the date of birth for traveller '+(i+1)+' on '+day+'.');
   }
   return {category,first_name:first,last_name:last,gender:v['gender'+i],dob};
 });
 const seats=legs.map((l,j)=>{
   const labels=next.map((p,i)=>v['assigned'+j+'_'+i]);
   if(new Set(labels).size!==next.length || labels.some(x=>!l.seats.includes(x)))throw Error('Assign each seat once on '+l.flight.number+'.');
   return labels;
 });
 legs.forEach((l,j)=>l.seats=seats[j]);people=next;contact=v.contact.trim();key='';
}
export async function review(record=true){
 if(completed)return showReceipt(false);
 if(people.length!==+s.search.travellers||!contact)return travellerStage(record);
 quotes=await Promise.all(legs.map(l=>api('quote/'+l.flight.id+'?'+new URLSearchParams({travellers:s.search.travellers,cabin:s.search.cabin,bags:l.bags}))));
 const total=quotes.reduce((v,q)=>v+q.total,0);key=key||crypto.randomUUID();page('review',record);
 const totals=Object.fromEntries(['base','baggage','discount','total'].map(k=>[k,quotes.reduce((sum,q)=>sum+Number(q[k]),0)]));
 main.innerHTML=title('Checkout','Review your itinerary',modes.find(m=>m[0]===mode)[1]+' · '+s.search.cabin)+
 '<div class="checkout-grid"><section class="stack">'+legs.map((l,i)=>
 '<article class="card"><div class="sectionhead"><h2>'+esc(routeText(l))+'</h2>'+btn('Edit seats or bags','editSeat:'+i)+'</div>'+timeline(l)+
 '<p>'+esc(s.search.cabin)+' · '+l.bags+' extra checked bag(s)</p><ul class="manifest">'+people.map((p,j)=>'<li><span>'+esc(p.first_name+' '+p.last_name)+' <small>'+p.category+'</small></span><b>'+esc(l.seats[j])+'</b></li>').join('')+
 '</ul><div class="spread"><span>Flight total</span><strong>'+money(quotes[i].total)+'</strong></div></article>').join('')+
 '<article class="card"><h2>Booking contact</h2><p>'+esc(contact)+'</p>'+btn('Edit travellers','travellers')+'</article></section>'+
 '<aside class="card summary"><h2>Fare summary</h2>'+bill(totals)+'<h3>Simulated payment</h3><p class="sub">Choose an outcome for this academic demonstration.</p>'+
 (s.user?'<form id="checkout" class="stack">'+select('Payment outcome','outcome',[['approve','Approve payment'],['decline','Decline payment']],'approve')+submit('Pay '+money(total)+' · simulation')+'</form>':btn('Sign in to pay','auth-review',true))+'</aside></div>';
}
function showReceipt(record=true){

    page('receipt',record);

    // Preserve failed transaction and rollback interface
    if(!lastResult.ok){
        main.innerHTML = result(lastResult) +
            '<div class="actions">' +
            btn('My bookings','bookings',true) +
            btn('New search','newSearch') +
            btn('Review and retry','retry') +
            '</div>';
        return;
    }

    // Calculate total fare from existing quotes
    const totals = Object.fromEntries(
        ['base','baggage','discount','total'].map(k => [
            k,
            quotes.reduce((sum,q) => sum + Number(q[k]),0)
        ])
    );

    main.innerHTML = `
        <section class="receipt-success">
            <div class="receipt-check">✓</div>

            <div>
                <h1>Booking confirmed!</h1>
                <p>Your flight reservation has been
                   successfully completed.</p>
                <small>Thank you for choosing AIRLINE.</small>
            </div>
        </section>

        <div class="checkout-grid">

            <section class="stack">

                <article class="card">
                    <h2>Booking reference</h2>
                    <p class="uuid">
                        ${esc(lastResult.reference)}
                    </p>
                    <p>Trip type:
                        ${esc(modes.find(m=>m[0]===mode)[1])}
                    </p>
                </article>

                ${legs.map((l,i)=>`
                    <article class="card">

                        <h2>Flight ${i+1} · Trip details</h2>

                        ${timeline(l)}

                        <p>
                            ${esc(s.search.cabin)} Class
                            · ${l.bags} extra checked bag(s)
                        </p>

                        <h3>Traveller confirmation</h3>

                        <ul class="manifest">
                            ${people.map((p,j)=>`
                                <li>
                                    <span>
                                        ${esc(p.first_name+' '+p.last_name)}
                                        <small>
                                            ${esc(p.category)}
                                        </small>
                                    </span>
                                    <b>Seat ${esc(l.seats[j])}</b>
                                </li>
                            `).join('')}
                        </ul>

                        <div class="spread">
                            <span>Flight total</span>
                            <strong>
                                ${money(quotes[i].total)}
                            </strong>
                        </div>

                        ${btn(
                            'View invoice',
                            'invoice:'+(lastResult.references?.[i] || lastResult.reference)
                        )}

                    </article>
                `).join('')}

                <article class="card">
                    <h2>Booking contact</h2>
                    <p>${esc(contact)}</p>
                </article>

                <article class="card">
                    <h2>Transaction details</h2>
                    <p>Database transaction: Committed</p>
                    <p>Simulated payment: Approved</p>
                </article>

                ${s.user?.can_demo ? result(lastResult) : ''}

            </section>

            <aside class="card summary">

                <h2>Fare summary</h2>

                <p>${people.length} Traveller(s)</p>

                <dl class="bill">

                    <dt>Base fare</dt>
                    <dd>${money(totals.base)}</dd>

                    <dt>Extra baggage</dt>
                    <dd>${money(totals.baggage)}</dd>

                    <dt>Group discount</dt>
                    <dd>${money(-totals.discount || 0)}</dd>

                    <dt>Total paid (simulation)</dt>
                    <dd><strong>${money(totals.total)}</strong></dd>

                </dl>

                <div class="receipt-status">
                    ✓ Booking confirmed
                </div>

                ${btn('My bookings','bookings',true)}
                ${btn('Book another flight','newSearch')}

            </aside>

        </div>
    `;
}
export async function click(act,el){
 const [a,v]=act.split(':');
 switch(a){
 case 'cabin':syncSearch();s.search.cabin=v;invalidate(0);return redrawSearch();
 case 'mode':syncSearch();if(mode!==v){mode=v;invalidate(0);legs=legs.slice(0,1);if(mode!=='one-way')legs.push(leg(legs[0].destination,mode==='round-trip'?legs[0].origin:'',legs[0].date))}return redrawSearch();
 case 'swap':{syncSearch();const l=legs[+v];[l.origin,l.destination]=[l.destination,l.origin];if(mode==='round-trip'){legs[1].origin=l.destination;legs[1].destination=l.origin}invalidate(+v);return redrawSearch()}
 case 'addLeg':syncSearch();if(legs.length<4)legs.push(leg(legs.at(-1).destination,'',legs.at(-1).date));return redrawSearch();
 case 'removeLeg':syncSearch();if(legs.length>2)legs.pop();key='';return redrawSearch();
 case 'explore':originMap='';exploreFilters={mode,returnDate:mode==='round-trip'?legs[1]?.date:''};return explore();
 case 'pick':return openDestination(mapRows.find(o=>o.id===+v));
 case 'calendar':calendarSource=stage;month='';return calendar();
 case 'month':{const d=new Date(month+'-01T00:00:00Z');d.setUTCMonth(d.getUTCMonth()+Number(v));month=d.toISOString().slice(0,7);return calendar()}
 case 'day':legs[0].date=v;if(mode==='round-trip'&&legs[1].date<v)legs[1].date=v;invalidate(0);active=0;return calendarSource==='results'?results():home();
 case 'bestSort':
    s.search.sort = 'best';
    return results(false,true);

case 'cheapSort':
    s.search.sort = 'fare';
    return results(false,true);

case 'compare':return compare();
 case 'flight':return seats(+v);
 case 'seat':{const l=current();if(l.seats.includes(v))l.seats=l.seats.filter(x=>x!==v);else if(+s.search.travellers===1)l.seats=[v];else if(l.seats.length<+s.search.travellers)l.seats.push(v);else throw Error('Deselect a seat before choosing another.');key='';el.setAttribute('aria-pressed',l.seats.includes(v));chosen();break}
 case 'travellers':return travellerStage();
 case 'fillProfile':{
   const form=document.querySelector('#travellers');
   for(const field of ['first_name','last_name','gender','dob'])if(s.user?.[field])form.elements[field+v].value=s.user[field];
   if(!s.user?.first_name||!s.user?.dob)alertUser('Complete any missing profile details below.');
   break;
 }
 case 'editSeat':active=+v;return seats(current().flight.id);
 case 'backResults':return results();
 case 'backSearch':return home();
 case 'prevLeg':active--;return seats(current().flight.id);
 case 'next':if(current().seats.length!==+s.search.travellers)throw Error('Select one seat per traveller.');if(active<legs.length-1){active++;compared=[];return results()}return travellerStage();
 case 'bookings':return bookings();
 case 'tripFilter':return filterTrips(v);
 case 'returnTrips':return returnTrips();
 case 'invoice':return invoice(v);
 case 'print':return window.print();
 case 'newSearch':clearTrip();return home();
 case 'retry':completed=false;key='';return review();
 case 'askcancel':main.innerHTML=title('Cancellation','Cancel this booking?','All legs will be cancelled and refunded in this simulation.')+'<p class="uuid">'+esc(v)+'</p><div class="actions">'+btn('Confirm cancellation','cancel:'+v,true)+btn('Keep booking','bookings')+'</div>';break;
 case 'cancel':{const r=await api('cancel',{reference:v});notify();main.innerHTML=result(r)+'<div class="actions">'+btn('My bookings','bookings')+'</div>';break}
 }
}
export async function form(id,f){
 if(id==='mapFilters'){
   const x=data(f);
   if(x.mode==='round-trip'&&x.date&&x.returnDate&&x.returnDate<x.date)throw Error('Return date must follow departure.');
   adults=Number(f.querySelector('#adultCount').textContent);children=Number(f.querySelector('#childCount').textContent);
   invalidate(0);s.search.travellers=String(adults+children);s.search.cabin=x.cabin;originMap=x.origin;exploreFilters=x;return explore(false);
 }
 if(id==='search'){
 syncSearch();legs.forEach((l,i)=>{l.origin=airportCode(l.origin);l.destination=airportCode(l.destination);if(l.origin===l.destination)throw Error('Choose different airports.');if(i&&l.date<legs[i-1].date)throw Error('Each flight date must follow the previous one.')});
 active=0;s.search.sort='best';compared=[];departureFilter='any';priceFilter='any';completed=false;return results();
 }
 if(id==='travellers'){saveTravellers(f);return review()}
 if(id==='checkout'){
 if(completed)return showReceipt(false);
 const pay={key,mode,passengers:people,contact,cabin:s.search.cabin,approve:data(f).outcome==='approve',legs:legs.map((l,i)=>({flight:l.flight.id,seats:l.seats,bags:l.bags,quoted:quotes[i].total}))};
 lastResult=await api('checkout',pay);completed=true;notify();showReceipt();
 }
}
export async function change(el){
 if(el.name==='departFilter'){departureFilter=el.value;return results(false,true)}
 if(el.name==='priceFilter'){priceFilter=el.value;return results(false,true)}
 if(el.name==='sort'){s.search.sort=el.value;return results(false,true)}
 if(el.name==='bags'){current().bags=+el.value;key='';return updateSeatFare()}
 if(el.name==='compare'){const id=+el.value;if(el.checked&&compared.length===3){el.checked=false;throw Error('Compare up to three flights.')}compared=el.checked?[...compared,id]:compared.filter(n=>n!==id)}
 if(el.form?.id==='mapFilters' && el.name==='mode')el.form.elements.returnDate.closest('label').hidden=el.value!=='round-trip'
}
window.addEventListener('popstate',async e=>{
 if(location.pathname==='/database-demo')return;
 try{const target=e.state?.flightStep||'home';
 if(completed&&['travellers','review','seats','receipt','results'].includes(target))return showReceipt(false);
 active=Math.max(0,Math.min(e.state?.leg||0,legs.length-1));
 if(target==='results'&&current())return await results(false);
 if(target==='seats'&&current()?.flight)return await seats(current().flight.id,false);
 if(target==='travellers'&&legs.length&&legs.every(l=>l.flight&&l.seats.length===+s.search.travellers))return travellerStage(false);
 if(target==='review'&&legs.length&&legs.every(l=>l.flight&&l.seats.length===+s.search.travellers))return await review(false);
 if(target==='calendar')return await calendar(false);if(target==='explore')return await explore(false);
 if(target==='compare'&&compared.length>=2)return compare(false);
 await home(false);
 }catch(e){alertUser(e.message)}
});
