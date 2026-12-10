const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('assert/strict');
const root=path.resolve(__dirname,'..'),url=process.env.AIRLINE_TEST_URL||'http://127.0.0.1:5068';
let browser;
(async()=>{browser=await chromium.launch({channel:'chrome'});const p=await browser.newPage();await p.goto(url);
const click=s=>p.getByRole('button',{name:s,exact:true}).first().click();
await click('Sign in');await click('Create an account');const name="QA <Group> & Co";
await p.getByLabel('Display name').fill(name);await p.getByLabel('Email address').fill('ui-'+Date.now()+'@airline.test');
await p.getByLabel('Password').fill(require('crypto').randomUUID());await p.locator('#register [type=submit]').click();await click('My profile');assert.equal(await p.getByLabel('Display name').inputValue(),name);
const safe=await p.evaluate(async v=>{const {esc}=await import('/static/lib.js');const div=document.createElement('div');div.innerHTML=esc(v);return div.textContent===v&&div.childElementCount===0},name);assert(safe);
await click('Sign out');await click('Sign in');const [mail,pw]=fs.readFileSync(path.join(root,'tmp/lab-state/demo-logins.txt'),'utf8').split(/\r?\n/).find(l=>l.startsWith('demo@')).trim().split(/\s+/);
await p.getByLabel('Email address').fill(mail);await p.getByLabel('Password').fill(pw);await p.locator('#login [type=submit]').click();await click('My bookings');
await p.locator('[data-act="tripFilter:Completed"]').click();await p.locator('.tripcard').first().waitFor();
assert.equal(await p.locator('.tripcard [data-act^="askcancel:"]').count(),0);await p.locator('[data-act="tripFilter:Cancelled"]').click();assert(await p.locator('.statechip.refunded').count()>0);
await p.locator('[data-act="tripFilter:Upcoming"]').click();await p.locator('.tripcard .confirmed').first().waitFor();
const checks=['Browser registration and profile rendering retained literal punctuation and angle brackets.','Shared HTML escaper produced one text node and no markup children.','Upcoming, completed and cancelled filters rendered live records; completed trips suppressed cancellation; refunded trips showed refund status.'];
fs.writeFileSync(path.join(root,'docs/outputs/bookings-ui.json'),JSON.stringify(checks,null,2));console.log(checks.join('\n'))
})().catch(e=>{console.error(e.name+': browser state check failed');process.exitCode=1}).finally(async()=>{if(browser)await browser.close()});
