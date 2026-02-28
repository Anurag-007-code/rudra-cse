// ── TAB FUNCTIONS ──
function heroTab(el, id) {
  document.querySelectorAll('.pc-tab').forEach(t => t.classList.remove('active'));
  el.classList.add('active');
  ['ht','hc','hv','ha'].forEach(t => document.getElementById(t).style.display = (t===id)?'block':'none');
}
function currTab(el, id) {
  document.querySelectorAll('.curr-tab').forEach(t => t.classList.remove('active'));
  el.classList.add('active');
  ['cp-text','cp-code','cp-vis','cp-aud'].forEach(t => document.getElementById(t).style.display=(t===id)?'block':'none');
}

// ── SCROLL REVEAL ──
const obs = new IntersectionObserver(entries => {
  entries.forEach(e => { if(e.isIntersecting) e.target.classList.add('visible'); });
}, {threshold:0.1});
document.querySelectorAll('.reveal').forEach(el => obs.observe(el));

// ── LEVEL DATA ──
const levels = {
  beginner: {
    eyebrowColor: '#2d7a4a',
    eyebrow: 'Level 1 · Beginner Path',
    title: 'Your <em>Foundation</em><br/>Curriculum',
    sub: 'You\'re starting strong. Your curriculum begins with Python essentials and mathematical intuition — no prior ML knowledge assumed. Every concept is explained from the ground up.',
    icon: '🌱',
    levelLabel: 'Level 1',
    badgeName: 'Beginner',
    badgeBorder: '#2d7a4a',
    phases: [
      { num:'I', title:'Python & Mathematics Foundations', topics:['Python Basics & Syntax','NumPy & Pandas Essentials','Linear Algebra Intuition','Probability & Statistics','Data Visualization with Matplotlib'], open:true },
      { num:'II', title:'Core ML Concepts', topics:['What is Machine Learning?','Types of Learning (Supervised, Unsupervised)','The Training & Testing Split','Overfitting & Underfitting','Model Evaluation Metrics'], open:false },
      { num:'III', title:'First Algorithms', topics:['Linear Regression','Logistic Regression','K-Nearest Neighbours','Decision Trees','Naive Bayes'], open:false },
      { num:'IV', title:'Building Your First Model', topics:['Data Preprocessing','Feature Engineering Basics','Using Scikit-learn','Training & Evaluating a Model','Mini-Project: Predict House Prices'], open:false },
    ]
  },
  intermediate: {
    eyebrowColor: '#b8922a',
    eyebrow: 'Level 2 · Intermediate Path',
    title: 'Your <em>Practitioner\'s</em><br/>Curriculum',
    sub: 'You know the basics. Your curriculum dives into real algorithms, neural networks, and model optimization — the skills that turn knowledge into capability.',
    icon: '⚡',
    levelLabel: 'Level 2',
    badgeName: 'Intermediate',
    badgeBorder: '#b8922a',
    phases: [
      { num:'I', title:'Advanced Classical Algorithms', topics:['Support Vector Machines','Random Forests & Ensemble Methods','Gradient Boosting (XGBoost)','Dimensionality Reduction (PCA)','Clustering (K-Means, DBSCAN)'], open:true },
      { num:'II', title:'Neural Networks & Deep Learning', topics:['Perceptrons & Activation Functions','Feedforward Neural Networks','Backpropagation in Depth','Gradient Descent Variants','Regularization Techniques'], open:false },
      { num:'III', title:'Model Optimization', topics:['Hyperparameter Tuning','Cross-Validation Strategies','Learning Rate Scheduling','Batch Normalization','Early Stopping'], open:false },
      { num:'IV', title:'Applied ML Projects', topics:['Image Classification (CNN)','Sentiment Analysis (NLP)','Time Series Forecasting','Recommender Systems','Capstone: End-to-End ML Pipeline'], open:false },
    ]
  },
  advanced: {
    eyebrowColor: '#b84444',
    eyebrow: 'Level 3 · Advanced Path',
    title: 'Your <em>Research-Grade</em><br/>Curriculum',
    sub: 'You think in architectures. Your curriculum covers transformer internals, cutting-edge optimization, generative models, and production ML systems at scale.',
    icon: '🔬',
    levelLabel: 'Level 3',
    badgeName: 'Advanced',
    badgeBorder: '#b84444',
    phases: [
      { num:'I', title:'Transformer Architecture & Attention', topics:['Self-Attention Mechanism Deep Dive','Multi-Head Attention','Positional Encoding','BERT, GPT, T5 Architectures','Vision Transformers (ViT)'], open:true },
      { num:'II', title:'Generative Models', topics:['Variational Autoencoders (VAE)','Generative Adversarial Networks','Diffusion Models','Flow-Based Models','Evaluating Generative Quality'], open:false },
      { num:'III', title:'Advanced Optimization Theory', topics:['Second-Order Optimization','Adam, AdamW, LAMB','Loss Landscapes & Saddle Points','Neural Tangent Kernel','Sharpness-Aware Minimization'], open:false },
      { num:'IV', title:'Production ML & MLOps', topics:['Model Serving & Inference Optimization','Quantization & Pruning','Distributed Training Strategies','ML Monitoring & Drift Detection','Research Paper: Implement from Scratch'], open:false },
    ]
  }
};

let selectedLevel = null;

function selectLevel(el, level) {
  document.querySelectorAll('.level-card').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
  selectedLevel = level;
  const cont = document.getElementById('modalContinue');
  const hint = document.getElementById('modalHint');
  cont.disabled = false;
  cont.style.opacity = '1';
  cont.style.cursor = 'pointer';
  const names = {beginner:'Beginner',intermediate:'Intermediate',advanced:'Advanced'};
  hint.innerHTML = `Selected: <span>${names[level]}</span>`;
}

function openModal() {
  document.getElementById('levelModal').classList.add('open');
  document.body.style.overflow = 'hidden';
}
function closeModal() {
  document.getElementById('levelModal').classList.remove('open');
  document.body.style.overflow = '';
}

function openPath() {
  if(!selectedLevel) return;
  const d = levels[selectedLevel];

  // populate hero
  document.getElementById('pathEyebrow').style.color = d.eyebrowColor;
  document.getElementById('pathEyebrow').style.setProperty('--before-bg', d.eyebrowColor);
  document.getElementById('pathEyebrow').textContent = d.eyebrow;
  document.getElementById('pathTitle').innerHTML = d.title;
  document.getElementById('pathSub').textContent = d.sub;
  document.getElementById('badgeIcon').textContent = d.icon;
  document.getElementById('badgeLevelLabel').textContent = d.levelLabel;
  document.getElementById('badgeLevelLabel').style.color = d.badgeBorder;
  document.getElementById('badgeName').textContent = d.badgeName;
  document.getElementById('pathBadge').style.borderColor = d.badgeBorder;

  // build curriculum
  const container = document.getElementById('curriculumPhases');
  container.innerHTML = '';
  d.phases.forEach((phase, i) => {
    const div = document.createElement('div');
    div.className = 'phase' + (phase.open ? ' open' : '');
    div.innerHTML = `
      <div class="phase-header" onclick="togglePhase(this)">
        <div class="phase-num" style="color:${d.badgeBorder}">${phase.num}</div>
        <div class="phase-title">${phase.title}</div>
        <div class="phase-count">${phase.topics.length} topics</div>
        <div class="phase-toggle">▾</div>
      </div>
      <div class="phase-topics">
        ${phase.topics.map((t,j) => `
          <div class="phase-topic">
            <div class="phase-topic-dot" style="background:${i===0?d.badgeBorder:'var(--border-d)'}"></div>
            ${t}
            <div class="phase-topic-lock">${i===0?'':'🔒'}</div>
          </div>`).join('')}
      </div>`;
    container.appendChild(div);
  });

  document.getElementById('startBarTitle').textContent = `Your ${d.badgeName} path is ready.`;
  document.getElementById('startBarSub').textContent = `${d.phases.reduce((a,p)=>a+p.topics.length,0)} topics · All 4 formats · Fully personalized`;

  closeModal();
  document.getElementById('pathScreen').classList.add('open');
  document.body.style.overflow = 'hidden';
  window.scrollTo(0,0);
}

function closePath() {
  document.getElementById('pathScreen').classList.remove('open');
  document.body.style.overflow = '';
}

function togglePhase(header) {
  const phase = header.parentElement;
  phase.classList.toggle('open');
}

// Wire up ALL "Begin Your Journey" buttons
document.querySelectorAll('.btn-primary, .btn-nav-cta').forEach(btn => {
  btn.addEventListener('click', openModal);
});
document.querySelectorAll('.btn-start').forEach(btn => {
  btn.addEventListener('click', openDashboard);
});