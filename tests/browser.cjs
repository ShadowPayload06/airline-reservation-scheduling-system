// Real Windows Chrome and Flask. Run on a separately provisioned lab database.
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'..');
const base=process.env.AIRLINE_TEST_URL||'http://127.0.0.1:5068';
const stateDir=process.env.AIRLINE_STATE_DIR||path.join(root,'tmp','lab-state');
const logins=fs.readFileSync(path.join(stateDir,'demo-logins.txt'),'utf8').trim().split(/\r?\n/).map(l=>l.trim().split(/\s+/));
const record={platform:process.platform,checks:[],load_ms:[],search_ms:[],trace:{},screens:[]};
const out=path.join(root,'docs','outputs');
let browser,phase='startup';
const done=s=>{record.checks.push(s);console.log('PASS '+s)};
const button=(p,name)=>p.getByRole('button',{name,exact:true});
async function shot(locator,name){await locator.screenshot({path:path.join(root,'screenshots','live-'+name+'.png')});record.screens.push(name)}
async function login(p,role){
 const [mail,pw]=logins.find(([m])=>m.startsWith(role+'@'));
 await button(p,'Sign in').first().click();await p.getByLabel('Email address').fill(mail);await p.getByLabel('Password').fill(pw);
 await p.locator('#login [type="submit"]').click();await p.locator('#search').waitFor();
}
async function run(){
 browser=await chromium.launch({channel:'chrome',headless:true});record.chrome=browser.version();
 const ctx=await browser.newContext({viewport:{width:1260,height:760},deviceScaleFactor:1.25});
 const a=await ctx.newPage(),b=await ctx.newPage();a.setDefaultTimeout(16000);b.setDefaultTimeout(16000);
 const external=[];await ctx.route('**/*',route=>{const url=new URL(route.request().url());if(['127.0.0.1','localhost'].includes(url.hostname))return route.continue();external.push(url.hostname);return route.abort()});
 const errors=[];for(const p of [a,b])p.on('pageerror',e=>errors.push(e.message));
 const get=async(p,url)=>await (await p.request.get(base+'/api/'+url)).json();
 const search=()=>button(a,'Search flights').click();
 const openSeats=async()=>{await button(a,'Choose seats').first().click();await a.locator('.seatmap').waitFor()};
 const selectSeat=async()=>{const seat=a.locator('.seat:enabled').first();await seat.focus();await a.keyboard.press('Space');assert.equal(await seat.getAttribute('aria-pressed'),'true')};
 const next=()=>button(a,'Choose next flight').click();
 const home=async()=>{await button(a,'Flights').click();await a.locator('#search').waitFor()};
 const paid=async(decline=false)=>{
    if(decline)await a.getByLabel('Payment outcome').selectOption('decline');
    const request=a.waitForRequest(r=>r.url().endsWith('/api/checkout')&&r.method()==='POST');
    const response=a.waitForResponse(r=>r.url().endsWith('/api/checkout')&&r.request().method()==='POST');
    await a.locator('#checkout button[type=submit]').click();
    const payload=(await request).postDataJSON(),r=await (await response).json();
    assert.equal(r.ok,!decline,JSON.stringify(r));await a.locator('.ticket .outcome').waitFor();
    return {payload,r}
 };
 await b.goto(base+'/database-demo');const origin=await b.evaluate(()=>performance.timeOrigin);
 await b.getByRole('heading',{name:'Sign in to follow your actions'}).waitFor();
 phase='search';
 for(let i=0;i<5;i++){
   let t=performance.now();await a.goto(base);await a.locator('.dest').first().waitFor();record.load_ms.push(Math.round(performance.now()-t));
   const box=await button(a,'Search flights').boundingBox();assert(box.y+box.height<760);
   t=performance.now();await search();await button(a,'Choose seats').first().waitFor();record.search_ms.push(Math.round(performance.now()-t));
 }
 await home();await a.locator('.dest').first().waitFor();await shot(a,'search');
 await a.goto(base);await a.keyboard.press('Tab');assert.equal(await a.evaluate(()=>document.activeElement.textContent),'Skip to content');
 done('Five live loads and searches; above-fold search and keyboard skip link');
 phase='discovery';await button(a,'Explore').click();await a.locator('.exploremap a').first().waitFor();await shot(a,'explore');
 await a.locator('.exploremap a').first().click();await button(a,'Choose seats').first().waitFor();
 await a.goto(base);await button(a,'Fare calendar').click();await a.locator('.calendar button:enabled').first().waitFor();await shot(a,'calendar');
 await a.locator('.calendar button:enabled').first().click();await search();
 await a.locator('input[name=compare]').nth(0).check();await a.locator('input[name=compare]').nth(1).check();await button(a,'Compare flights').click();await shot(a,'comparison');await button(a,'Back to results').click();
 done('Explore pin, priced calendar date and side-by-side comparison open valid live results');
 await a.getByLabel('Departure time').selectOption('pm');await a.waitForFunction(()=>document.querySelector('article.result .big')?.textContent.startsWith('16:10'));
 await a.getByLabel('Departure time').selectOption('any');await a.waitForFunction(()=>document.querySelectorAll('article.result').length>=2);await a.getByLabel('Maximum fare').selectOption({index:1});await a.waitForFunction(()=>document.querySelectorAll('article.result').length===1);
 done('Departure-time and price filters match the live rows');
 phase='passenger';await login(a,'demo');await search();await openSeats();await selectSeat();await shot(a.locator('.seatmap'),'seats');
 const chosen=await a.locator('#chosen').textContent();await button(a,'Review fare').click();await button(a,'Edit seats').click();assert.equal(await a.locator('#chosen').textContent(),chosen);await button(a,'Review fare').click();await shot(a,'review');
 const {payload,r}=await paid();const ref=r.reference;const payId=r.actions[1][1];record.trace.reference=ref;
 await b.locator('article.workflow > .uuid').filter({hasText:payId}).first().waitFor();assert.equal(await b.evaluate(()=>performance.timeOrigin),origin);
 await shot(a.locator('section.ticket'),'booking');await b.setViewportSize({width:606,height:740});await shot(b.locator('table.evidence').first(),'payment-rows');
 record.trace.payment=(await get(b,'workflow?action='+payId)).detail;record.trace.booking=(await get(b,'workflow?action='+r.actions[0][1])).detail;
 assert(record.trace.payment.evidence.some(e=>e.relation==='payment'&&e.new_row.ref===ref));
 const csrf=(await get(a,'session')).csrf;
 const retry=await a.request.post(base+'/api/checkout',{data:payload,headers:{'X-CSRF-Token':csrf}});assert.deepEqual(await retry.json(),r);
 await a.goBack();await a.locator('section.ticket').waitFor();assert.equal(await a.locator('#checkout').count(),0);
 done('One-way checkout, exact live workflow ID, preserved seats and idempotent network replay');
 await button(a,'My bookings').first().click();const ticket=a.locator('article.ticket').filter({hasText:ref});await ticket.waitFor();await shot(ticket,'trip-card');await ticket.getByRole('button',{name:'View invoice'}).first().click();
 await a.getByText('Not valid for travel',{exact:true}).waitFor();await shot(a.locator('article.card'),'invoice');
 for(const fmt of ['json','xml']){const contents=await (await a.request.get(base+'/api/ticket/'+ref+'/'+fmt)).text();assert(contents.includes('Not valid for travel'));fs.writeFileSync(path.join(out,'ticket.'+fmt),contents)}
 await button(a,'Back to bookings').click();await ticket.getByRole('button',{name:'Cancel booking'}).click();await button(a,'Confirm cancellation').click();
 const cancelLink=await a.getByRole('link',{name:/Explain this action.*Cancellation/}).getAttribute('href');
 record.trace.cancel=(await get(b,'workflow?action='+cancelLink.split('=')[1])).detail;assert(record.trace.cancel.evidence.some(e=>e.relation==='refund'));
 await b.locator('article.workflow > .uuid').filter({hasText:record.trace.cancel.id}).first().waitFor();
 await shot(b.locator('table.evidence tr').filter({hasText:'Simulated refund issued'}).first(),'refund');
 done('Printable invoice, XML/JSON ticket marks, cancellation and captured refund');
 phase='decline';await home();await search();await openSeats();await selectSeat();await button(a,'Review fare').click();
 const fail=await paid(true);record.trace.decline=(await get(b,'workflow?action='+fail.r.actions[1][1])).detail;
 assert(record.trace.decline.evidence.every(e=>JSON.stringify(e.old_row)===JSON.stringify(e.new_row)));
 await b.locator('article.workflow > .uuid').filter({hasText:fail.r.actions[1][1]}).first().waitFor();await shot(b.locator('table.evidence').first(),'decline-rows');
 done('Declined payment gives a rollback ID and unchanged row images');
 for(const trip of ['Round trip','Multi-city']){
    phase=trip;await home();await button(a,trip).click();
    if(trip==='Multi-city'){await a.locator('[name=to1]').fill('CCU')}
    await search();await openSeats();await selectSeat();await next();await openSeats();await selectSeat();await button(a,'Review fare').click();
    const multi=await paid();assert.equal(multi.r.references.length,2);
    await button(a,'My bookings').first().click();const group=a.locator('article.ticket').filter({hasText:multi.r.reference});
    await group.getByRole('button',{name:'View invoice'}).first().waitFor();assert.equal(await group.locator('.tripleg').count(),2);await shot(group,trip==='Round trip'?'round-booking':'multi-booking');
    await group.getByRole('button',{name:'Cancel booking'}).click();await button(a,'Confirm cancellation').click();await a.getByRole('link',{name:/Explain this action.*Cancellation/}).waitFor();
    const tickets=(await get(a,'bookings')).rows.filter(x=>multi.r.references.includes(x.ref));assert(tickets.length===2&&tickets.every(x=>x.refunded===x.total));
    done(trip+' books two ordered legs atomically and refunds both')
    await a.goto(base);
 }
 phase='responsive';await a.setViewportSize({width:606,height:740});await button(a,'Search flights').waitFor();
 for(const p of [a,b])assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 const sb=await button(a,'Search flights').boundingBox();assert(sb.y+sb.height<740);await shot(a,'split-search');
 await button(a,'My profile').click();await button(a,'Sign out').click();await b.getByRole('heading',{name:'Sign in to follow your actions'}).waitFor();
 done('606 CSS-pixel split layout at 1.25 device scale and cross-tab sign-out');
 phase='staff';await a.setViewportSize({width:1260,height:760});await login(a,'staff');await button(a,'Operations').click();
 const ops=await get(a,'operations'),f=ops.flights.find(x=>x.number==='AL 201');
 // A new number on the same aircraft and interval invokes the overlap constraint without editing the original.
 await a.locator('#schedule [name=number]').fill('QA 404');await a.locator('#schedule [name=plane]').selectOption(String(f.plane));
 await a.locator('#schedule [name=origin]').selectOption(f.origin);await a.locator('#schedule [name=destination]').selectOption(f.destination);
 for(const field of ['departure','arrival'])await a.locator('#schedule [name='+field+']').fill(f[field].slice(0,16));
 await a.locator('#schedule [name=fare]').fill(String(f.fare));await button(a,'Save schedule').click();
 const sl=await a.getByRole('link',{name:/Explain this action.*Scheduling/}).getAttribute('href');
 record.trace.conflict=(await get(b,'workflow?action='+sl.split('=')[1])).detail;assert.equal(record.trace.conflict.outcome,'Rolled back');
 await shot(a.locator('.ticket'),'conflict');await button(a,'My profile').click();await button(a,'Sign out').click();
 await login(a,'admin');await button(a,'Admin').click();await a.getByRole('heading',{name:'Net revenue by flight'}).waitFor();
 done('Staff scheduling conflict and administrator revenue report');
 assert.deepEqual(external,[]);done('All essential requests used localhost with external HTTP blocked');assert.deepEqual(errors,[]);done('No uncaught browser errors');record.environment='Isolated PostgreSQL 19, real Flask HTTP, Windows Chrome; no intercepted API calls.';
 fs.writeFileSync(path.join(out,'live-browser.json'),JSON.stringify(record,null,2));
}
run().catch(e=>{let msg=e.message;for(const [,pw] of logins)msg=msg.split(pw).join('[hidden]');console.error('FAIL '+phase+': '+msg);process.exitCode=1}).finally(async()=>{if(browser)await browser.close()});
