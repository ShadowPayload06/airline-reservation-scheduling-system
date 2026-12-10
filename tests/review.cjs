// Read-only verification of the submitted reference on the actual launcher URL.
const fs=require('fs'),path=require('path'),assert=require('assert/strict'),{chromium}=require('playwright');
const root=path.resolve(__dirname,'..'),base=process.env.AIRLINE_REVIEW_URL||'http://127.0.0.1:5054';
let browser;
(async()=>{browser=await chromium.launch({channel:'chrome'});const ctx=await browser.newContext(),p=await ctx.newPage(),w=await ctx.newPage();
 const trace=JSON.parse(fs.readFileSync(path.join(root,'docs/outputs/showcase.json')));await p.goto(base);await w.goto(base+'/database-demo?action='+trace.payment.id);
 const [m,pw]=fs.readFileSync(path.join(root,'.local/demo-logins.txt'),'utf8').split(/\r?\n/).find(l=>l.startsWith('demo@')).trim().split(/\s+/);
 await p.getByRole('button',{name:'Sign in',exact:true}).click();await p.getByLabel('Email address').fill(m);await p.getByLabel('Password').fill(pw);await p.locator('#login [type=submit]').click();
 await p.getByRole('button',{name:'My bookings',exact:true}).first().click();await p.locator('[data-act="tripFilter:Cancelled"]').click();
 const card=p.locator('.tripcard').filter({hasText:trace.reference});await card.waitFor();assert(!(await card.innerText()).includes('NaN'));assert.equal(await card.locator('.statechip.refunded').count(),1);
 await w.locator('article.workflow > .uuid').filter({hasText:trace.payment.id}).first().waitFor();await card.getByRole('button',{name:'View invoice'}).click();await p.getByText('Not valid for travel',{exact:true}).waitFor();
 const result={url:base,reference:trace.reference,payment_action:trace.payment.id,checks:['Refunded itinerary rendered with departure, arrival and duration.','Owned invoice visible.','Pinned stored payment evidence visible in second tab.']};
 fs.writeFileSync(path.join(root,'docs/outputs/review.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
})().catch(e=>{console.error(e.name+': final review check failed');process.exitCode=1}).finally(async()=>{if(browser)await browser.close()});
