import {main,state as s,api,esc,btn,input,select,submit,data,title,session,notify,alertUser} from './lib.js';
import * as booking from './booking.js';
import * as work from './workflow.js';
import * as ops from './ops.js';
const workflow=location.pathname==='/database-demo';
let intent='';
function nav(){
 const n=document.querySelector('#nav');
 if(workflow){n.innerHTML='<a href="/" target="_blank" rel="noopener" class="navlink">Flight search ↗</a>';return}
 const items=[['home','Flights'],['explore','Explore'],['bookings','My bookings']];
 if(['staff','admin'].includes(s.user?.role))items.push(['ops','Operations']);
 if(s.user?.role==='admin')items.push(['admin','Admin']);
 items.push([s.user?'profile':'login',s.user?'My profile':'Sign in']);
 n.innerHTML=items.map(([a,t])=>'<button class="navlink" data-act="'+a+'"><svg class="icon" aria-hidden="true"><use href="/static/icons.svg#'+({home:'plane',explore:'compass',bookings:'bag'}[a]||'person')+'"></use></svg>'+t+'</button>').join('');
}
function auth(register=false){

    main.innerHTML = `
        <section class="auth-container">

            <div class="auth-welcome">

                <span class="auth-brand">AIRLINE</span>

                <h1>Welcome aboard!</h1>

                <p>Your journey begins here.</p>

                <p class="auth-role-label">Login as:</p>

                <div class="auth-roles">

                    <button type="button"
                            class="auth-role active"
                            data-role="passenger">
                        Customer
                    </button>

                    <button type="button"
                            class="auth-role"
                            data-role="staff">
                        Staff
                    </button>

                    <button type="button"
                            class="auth-role"
                            data-role="admin">
                        Administrator
                    </button>

                </div>
            </div>

            <div class="auth-panel">

                <h2 id="authHeading">
                    ${register ? 'Join AIRLINE' : 'Customer login'}
                </h2>

                <p class="auth-description">
                    ${register
                        ? 'Create your account and start your journey.'
                        : 'Sign in to continue to your account.'}
                </p>

                <form id="${register ? 'register' : 'login'}"
                      class="auth-form">

                    ${register ? `

    <div class="register-section">
        <h3>Personal information</h3>
        <div class="register-progress"></div>
    </div>

    <div class="gender-options">
        <label>
            <input type="radio" name="gender" value="Male">
            Male
        </label>

        <label>
            <input type="radio" name="gender" value="Female">
            Female
        </label>

        <label>
            <input type="radio" name="gender" value="Other">
            Other
        </label>
    </div>

    <div class="register-names">
        ${input('First and middle name','first_name')}
        ${input('Last name','last_name')}
    </div>

    ${input('Date of birth','dob','','date')}

` : ''}

                    ${input('Email address','email','','email',
                            'autocomplete="username"')}

                    ${input('Password','password','','password',
                            register
                            ? 'autocomplete="new-password" minlength="8"'
                            : 'autocomplete="current-password"')}

                    ${register
    ? input('Confirm password','confirm_password','','password',
            'autocomplete="new-password" minlength="8"')
    : ''}

${submit(register ? 'Create account' : 'Sign in')}

                    <div class="auth-switch">
                        ${register
                            ? btn('Already registered? Sign in','login')
                            : btn('New to AIRLINE? Create an account','register')}
                    </div>

                </form>

            </div>

        </section>
    `;
}
// Handle login role selection
document.addEventListener('click', e => {

    const button = e.target.closest('.auth-role');

    if (!button) return;

    const role = button.dataset.role;
    const container = button.closest('.auth-container');

    container.querySelectorAll('.auth-role')
        .forEach(b => b.classList.remove('active'));

    button.classList.add('active');

    const headings = {
        passenger: 'Customer login',
        staff: 'Staff login',
        admin: 'Administrator login'
    };

    if (container.querySelector('#register')) {
        auth(false);
        document.querySelector(
            '.auth-role[data-role="' + role + '"]'
        ).click();
        return;
    }

    container.querySelector('#authHeading').textContent =
        headings[role];

    container.querySelector('.auth-switch').hidden =
        role !== 'passenger';
});
function profile(){
 const u=s.user;
 if(!u)return auth();
 const name=u.display_name||u.email;
 const initials=name.trim().split(/\s+/).slice(0,2).map(x=>x[0]).join('').toUpperCase();
 const type={passenger:'Customer',staff:'Staff',admin:'Administrator'}[u.role];
 main.innerHTML=title('Account','My profile')+'<div class="checkout-grid"><section class="stack"><article class="card"><div class="profile-banner"><span class="avatar">'+esc(initials)+'</span><div><h2>'+esc(name)+'</h2><p>'+esc(u.email)+' · '+esc(type)+'</p></div></div>'+
 '<h3>Personal information</h3><dl class="bill">'+[['First and middle name',u.first_name],['Last name',u.last_name],['Gender',u.gender],['Date of birth',u.dob]].map(([k,v])=>'<dt>'+k+'</dt><dd>'+esc(v||'Add to profile')+'</dd>').join('')+'</dl>'+
 '<details><summary>Edit personal information</summary><form id="profile" class="stack topspace"><div class="grid2">'+input('First and middle name','first_name',u.first_name,'text','maxlength="100"')+input('Last name','last_name',u.last_name,'text','maxlength="100"')+select('Gender','gender',[['','Choose gender'],...['Male','Female','Other'].map(x=>[x,x])],u.gender)+input('Date of birth','dob',u.dob,'date')+'</div>'+submit('Save personal information')+'</form></details></article>'+
 '<details class="card"><summary>Change password</summary><form id="password" class="stack topspace">'+input('Current password','current_password','','password','autocomplete="current-password" maxlength="200"')+input('New password','new_password','','password','autocomplete="new-password" minlength="8" maxlength="200"')+input('Confirm new password','confirm_password','','password','autocomplete="new-password" minlength="8" maxlength="200"')+submit('Change password')+'</form></details></section>'+
 '<aside class="card summary"><h2>Your account</h2>'+btn('My bookings','bookings',true)+btn('Sign out','logout')+'</aside></div>';
}
async function clicked(el){
 const act=el.dataset.act;
 if(workflow){if(act.startsWith('module:'))await work.showModule(act.split(':')[1]);return}
 if(act==='home'){intent='';await booking.home();return}
 if(act==='login'||act==='register'){auth(act==='register');return}
 if(act==='auth-review'){intent='review';auth();return}
 if(act==='bookings'&&!s.user){intent='bookings';auth();return}
 if(act==='logout'){await api('auth/logout',{});await session();notify();nav();intent='';booking.clearTrip();s.bookings=[];await booking.home();return}
 if(act.startsWith('desk:')){document.getElementById('desk-'+act.slice(5))?.scrollIntoView();return}
 if(act==='profile'){profile();return}if(act==='ops'){await ops.operations();return}if(act==='admin'){if(s.user?.role!=='admin'){alertUser('Access denied. Administrators only.');return}await ops.admin();return}
 await booking.click(act,el)
}
function navigating(active){
 main.inert=active;
 document.querySelector('#nav').inert=active;
}
document.addEventListener('click',async e=>{const el=e.target.closest('[data-act]');if(!el)return;try{if(el.dataset.busy)return;el.dataset.busy='1';if(!workflow&&!el.dataset.act.startsWith('seat:'))navigating(true);await clicked(el)}catch(err){alertUser(err.message)}finally{delete el.dataset.busy;navigating(false)}});
document.addEventListener('submit',async e=>{
 e.preventDefault();const f=e.target;if(f.dataset.busy)return;f.dataset.busy='1';const b=f.querySelector('[type="submit"]');if(b)b.disabled=true;
 try{navigating(true);const id=f.getAttribute("id");if(id==='login'||id==='register'){await api('auth/'+id,{
    ...data(f),
    ...(id === 'login' ? {
        role: document.querySelector('.auth-role.active')?.dataset.role || 'passenger'
    } : {})
});await session();notify();nav();const target=intent;intent='';if(s.user?.role==='admin')await ops.admin();else if(s.user?.role==='staff')await ops.operations();else if(target==='review')await booking.review();else if(target==='bookings')await booking.bookings();else await booking.home()}
 else if(id==='password'){await api('profile/password',data(f));await session();profile();alertUser('Password changed.')}
 else if(id==='profile'){await api('profile',data(f));await session();profile();alertUser('Profile saved.')}
 else{await booking.form(id,f);await ops.form(id,f)}
 }catch(err){alertUser(err.message)}finally{navigating(false);delete f.dataset.busy;if(b)b.disabled=false}
});
document.addEventListener('change',async e=>{try{if(e.target.id==='history')await work.choose(e.target.value);else{await booking.change(e.target);ops.edit(e.target)}}catch(err){alertUser(err.message)}});
async function init(){document.title=workflow?'Database Workflow · AIRLINE':'AIRLINE Booking';if(workflow){nav();work.start();return}try{await session();nav();if(s.user?.role==='admin')await ops.admin();else if(s.user?.role==='staff')await ops.operations();else await booking.home(false)}catch(err){main.innerHTML=title('Connection','Flight search unavailable',err.message)+'<p>Check the launcher window for the PostgreSQL connection status.</p>'}}
init();
