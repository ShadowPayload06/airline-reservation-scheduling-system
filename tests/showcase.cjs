// Record one dedicated booking on the presentation server. Cancel only the reference just created.
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'..'),url=process.env.AIRLINE_SHOWCASE_URL||'http://127.0.0.1:5054';
const line=fs.readFileSync(path.join(root,'.local/demo-logins.txt'),'utf8').split(/\r?\n/).find(l=>l.startsWith('demo@airline.test '));
const [mail,pw]=line.trim().split(/\s+/);let browser;
async function run(){
 browser=await chromium.launch({channel:'chrome'});const ctx=await browser.newContext({viewport:{width:1120,height:720},deviceScaleFactor:1.25});
 const a=await ctx.newPage(),b=await ctx.newPage();await a.goto(url);await b.goto(url+'/database-demo');
 const click=async(label)=>a.getByRole('button',{name:label,exact:true}).first().click();
 const action=async id=>(await(await b.request.get(url+'/api/workflow?action='+id)).json()).detail;
 const shot=async(loc,n)=>loc.screenshot({path:path.join(root,'screenshots','live-showcase-'+n+'.png')});
 await click('Sign in');await a.getByLabel('Email address').fill(mail);await a.getByLabel('Password').fill(pw);await a.locator('#login [type=submit]').click();
 await click('Search flights');await click('Choose seats');await a.locator('.seat:enabled').first().click();await click('Review fare');
 const response=a.waitForResponse(r=>r.url().endsWith('/api/checkout'));await a.locator('#checkout [type=submit]').click();
 const booking=await(await response).json();assert(booking.ok,booking.reason);const ref=booking.reference;
 const detail={reference:ref,booking:await action(booking.actions[0][1]),payment:await action(booking.actions[1][1])};
 await b.locator('article.workflow > .uuid').filter({hasText:detail.payment.id}).first().waitFor();await shot(a.locator('section.ticket'),'booking');
 await b.setViewportSize({width:610,height:720});await shot(b.locator('table.evidence').first(),'payment-rows');
 await click('My bookings');const trip=a.locator('article.tripcard').filter({hasText:ref});await trip.getByRole('button',{name:'View invoice'}).click();
 await shot(a.locator('article.invoicepanel'),'invoice');
 for(const fmt of ['json','xml']){const contents=await(await a.request.get(url+'/api/ticket/'+ref+'/'+fmt)).text();assert(contents.includes('Not valid for travel'));fs.writeFileSync(path.join(root,'docs/outputs','showcase-ticket.'+fmt),contents)}
 await click('Back to bookings');await trip.getByRole('button',{name:'Cancel booking'}).click();const canceled=a.waitForResponse(r=>r.url().endsWith('/api/cancel'));await click('Confirm cancellation');
 const result=await(await canceled).json();assert(result.ok);detail.cancel=await action(result.actions[0][1]);await b.locator('article.workflow > .uuid').filter({hasText:detail.cancel.id}).first().waitFor();
 await shot(b.locator('table.evidence tr').filter({has:b.locator('td:first-child strong',{hasText:/^refund$/})}).first(),'refund');
 fs.writeFileSync(path.join(root,'docs/outputs/showcase.json'),JSON.stringify(detail,null,2));console.log('Reviewable, refunded presentation booking:',ref);
}
run().catch(e=>{console.error(e.message.split(pw).join('[hidden]'));process.exitCode=1}).finally(async()=>{if(browser)await browser.close()});
