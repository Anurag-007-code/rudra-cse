/* ── FORGOT PASSWORD ── */
function openForgot() {
  document.getElementById('forgotModal').classList.add('open');
  document.body.style.overflow='hidden';
  fpGoStep1();
}
function closeForgot() {
  document.getElementById('forgotModal').classList.remove('open');
  document.body.style.overflow='';
}
function fpGoStep1() {
  ['fp-step1','fp-step2','fp-step3','fp-step4'].forEach(s => document.getElementById(s).classList.remove('active'));
  document.getElementById('fp-step1').classList.add('active');
}
function fpGoStep2() {
  const email = document.getElementById('fpEmail').value.trim();
  if(!email){ document.getElementById('fpEmail').style.borderColor='#b84444'; return; }
  document.getElementById('fpEmailDisplay').textContent = email;
  ['fp-step1','fp-step2','fp-step3','fp-step4'].forEach(s => document.getElementById(s).classList.remove('active'));
  document.getElementById('fp-step2').classList.add('active');
  document.getElementById('otp1').focus();
}
function fpGoStep3() {
  ['fp-step1','fp-step2','fp-step3','fp-step4'].forEach(s => document.getElementById(s).classList.remove('active'));
  document.getElementById('fp-step3').classList.add('active');
}
function fpGoStep4() {
  const p1 = document.getElementById('fpNewPwd').value;
  const p2 = document.getElementById('fpConfirmPwd').value;
  if(p1.length < 8){ document.getElementById('fpNewPwd').style.borderColor='#b84444'; return; }
  if(p1 !== p2){ document.getElementById('fpConfirmPwd').style.borderColor='#b84444'; return; }
  ['fp-step1','fp-step2','fp-step3','fp-step4'].forEach(s => document.getElementById(s).classList.remove('active'));
  document.getElementById('fp-step4').classList.add('active');
}
function otpMove(el, nextId) {
  if(el.value.length === 1 && nextId) document.getElementById(nextId).focus();
}
function checkPwdStrength(val) {
  const segs = ['ps1','ps2','ps3','ps4'];
  const colors = ['#b84444','#d4a94a','#b8922a','#2d7a4a'];
  const labels = ['Too short','Weak','Good','Strong'];
  let score = 0;
  if(val.length >= 8) score++;
  if(/[A-Z]/.test(val)) score++;
  if(/[0-9]/.test(val)) score++;
  if(/[^A-Za-z0-9]/.test(val)) score++;
  segs.forEach((s,i) => document.getElementById(s).style.background = i < score ? colors[score-1] : 'var(--border)');
  document.getElementById('pwdLabel').textContent = val.length === 0 ? 'Enter a password' : labels[Math.max(0,score-1)];
  document.getElementById('pwdLabel').style.color = score > 0 ? colors[score-1] : 'var(--muted)';
}
// Wire forgot link inside auth modal
const forgotLink = document.querySelector('.auth-forgot');
if (forgotLink) {
  forgotLink.addEventListener('click', function(e){
    e.preventDefault();
    closeAuth();
    openForgot();
  });
}

/* ── ONBOARDING QUIZ ── */
const obAnswers = {};
let obCurrentStep = 1;

function openOnboarding() {
  document.getElementById('onboardingScreen').classList.add('open');
  document.body.style.overflow='hidden';
  obGoStep(1);
}
function skipOnboarding() {
  document.getElementById('onboardingScreen').classList.remove('open');
  document.body.style.overflow='';
  openModal();
}
function obGoStep(n) {
  document.querySelectorAll('.ob-step').forEach(s => s.classList.remove('active'));
  const target = n === 'result' ? document.getElementById('ob-result') : document.getElementById('ob-q'+n);
  if(target) target.classList.add('active');
  obCurrentStep = n;
  const total = 6; const progress = n === 'result' ? 100 : (n/total)*100;
  document.getElementById('obProgressFill').style.width = progress+'%';
}
function obNext(nextStep) { obGoStep(nextStep); }
function obBack(prevStep) { obGoStep(prevStep); }

function obSelect(el, qKey) {
  el.closest('.ob-options').querySelectorAll('.ob-option').forEach(o => o.classList.remove('selected'));
  el.classList.add('selected');
  obAnswers[qKey] = el.querySelector('.ob-opt-title').textContent;
}
function obMultiSelect(el) {
  el.classList.toggle('selected');
  const selected = [...el.closest('.ob-options').querySelectorAll('.ob-option.selected')].map(o=>o.querySelector('.ob-opt-title').textContent);
  obAnswers['q5'] = selected.join(', ') || 'Not selected';
}
function updateTimeLabel(val) {
  const labels = {1:'15 minutes / day',2:'30 minutes / day',3:'1 hour / day',4:'2 hours / day',5:'3+ hours / day'};
  document.getElementById('timeLabel').textContent = labels[val];
  obAnswers['q4'] = labels[val];
}
function obShowResult() {
  if(!obAnswers['q4']) obAnswers['q4'] = '30 minutes / day';
  const cards = [
    { label:'Your Background',     value: obAnswers['q1'] || 'Some Exposure' },
    { label:'Learning Style',      value: obAnswers['q2'] || 'Reading & Writing' },
    { label:'Primary Goal',        value: obAnswers['q3'] || 'Personal Curiosity' },
    { label:'Daily Time',          value: obAnswers['q4'] },
    { label:'Topics of Interest',  value: obAnswers['q5'] || 'Deep Learning & NNs' },
    { label:'Challenge Preference',value: obAnswers['q6'] || 'Balanced Progression' },
  ];
  const container = document.getElementById('obResultCards');
  container.innerHTML = cards.map(c=>`
    <div class="ob-result-card">
      <div class="ob-result-card-label">${c.label}</div>
      <div class="ob-result-card-value">${c.value}</div>
    </div>`).join('');
  obGoStep('result');
}
function obFinish() {
  document.getElementById('onboardingScreen').classList.remove('open');
  document.body.style.overflow='';
  // Determine level from background answer
  const bg = obAnswers['q1'] || '';
  const levelMap = {
    'Complete Beginner':'beginner',
    'Some Exposure':'beginner',
    'Comfortable with Basics':'intermediate',
    'Advanced Practitioner':'advanced'
  };
  selectedLevel = levelMap[bg] || 'intermediate';
  openDashboard();
}

// Wire auth success button to open onboarding
document.getElementById('authSuccess').querySelector('.btn-primary').addEventListener('click', function(){
  closeAuth(); openOnboarding();
});
