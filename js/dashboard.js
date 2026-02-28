let currentLevel = 'intermediate';
let currentUser = null;
let currentCurriculum = null;
let currentTopic = '';

const LEVEL_META = {
  beginner: { name: 'Beginner Learner', color: '#2d7a4a' },
  intermediate: { name: 'Intermediate Learner', color: '#b8922a' },
  advanced: { name: 'Advanced Learner', color: '#b84444' }
};

function escHtml(str) {
  return (str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function textToHtml(text) {
  return escHtml(text || '').replace(/\n/g, '<br>');
}

async function apiJson(url, options) {
  const response = await fetch(url, Object.assign({ credentials: 'include' }, options || {}));
  const data = await response.json().catch(function () { return {}; });
  if (!response.ok || !data.ok) {
    throw new Error((data && data.error) || 'Request failed');
  }
  return data;
}

async function openDashboard() {
  try {
    const sessionData = await apiJson('/api/auth/session');
    if (!sessionData.logged_in) {
      openSignIn('signin');
      return;
    }

    if (selectedLevel) {
      await apiJson('/api/profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_level: selectedLevel })
      });
    }

    const profileData = await apiJson('/api/profile');
    currentUser = profileData.profile;
    currentLevel = (currentUser.target_level || selectedLevel || currentLevel).toLowerCase();
    const summaryData = await apiJson('/api/dashboard/summary');
    const curriculumData = await apiJson('/api/curriculum?level=' + encodeURIComponent(currentLevel));
    currentCurriculum = curriculumData.curriculum;

    renderDashboard(currentUser, summaryData.summary, currentCurriculum);
    document.getElementById('pathScreen').classList.remove('open');
    document.getElementById('dashboardScreen').classList.add('open');
    document.body.style.overflow = 'hidden';
    switchTabById('overview');

    const firstTopic = currentCurriculum.phases[0] && currentCurriculum.phases[0].topics[0];
    if (firstTopic) {
      await loadTopicLesson(firstTopic.title, false);
    }
  } catch (err) {
    alert('Unable to open dashboard: ' + err.message);
  }
}

function renderDashboard(user, summary, curriculum) {
  const levelMeta = LEVEL_META[currentLevel] || LEVEL_META.intermediate;
  const done = Number(summary.topics_completed || 0);
  const total = Number(summary.topic_total || curriculum.topic_total || 1);
  const progress = Math.round((done / Math.max(1, total)) * 100);

  document.getElementById('sidebarLevel').textContent = levelMeta.name;
  document.getElementById('sidebarLevel').style.color = levelMeta.color;
  document.getElementById('sidebarProgress').style.width = progress + '%';
  document.getElementById('sidebarProgress').style.background = levelMeta.color;

  const avatar = user.avatar_text || 'L';
  document.getElementById('dbAvatar').textContent = avatar;
  document.getElementById('sidebarAvatar').textContent = avatar;
  document.getElementById('profileLevelBadge').textContent = levelMeta.name;
  document.getElementById('profileLevelBadge').style.color = levelMeta.color;
  document.getElementById('profileLevelBadge').style.borderColor = levelMeta.color;

  const profileNameEl = document.querySelector('.db-profile-name');
  if (profileNameEl) profileNameEl.textContent = user.full_name || 'Learner';
  const progressLabelEl = document.querySelector('.db-progress-label');
  if (progressLabelEl) progressLabelEl.textContent = progress + '% complete - ' + done + ' of ' + total + ' topics';
  const greetEl = document.querySelector('.db-greeting-sub');
  if (greetEl) greetEl.textContent = 'Welcome back, ' + (user.first_name || 'Learner');
  document.getElementById('statTopics').textContent = String(done);

  renderCurriculumOverview(curriculum, levelMeta.color);
  renderFullCurriculum(curriculum, levelMeta.color);

  const continueTopic = (curriculum.phases[0] && curriculum.phases[0].topics[0] && curriculum.phases[0].topics[0].title) || 'Start Learning';
  document.getElementById('continueTitle').textContent = continueTopic;
}

function renderCurriculumOverview(curriculum, color) {
  const list = document.getElementById('currProgList');
  list.innerHTML = '';
  const firstPhase = curriculum.phases[0] || { topics: [] };
  const topTopics = firstPhase.topics.slice(0, 5);

  topTopics.forEach(function (topic, idx) {
    const row = document.createElement('div');
    row.className = 'curr-prog-item';
    row.style.cursor = 'pointer';
    row.innerHTML =
      '<div class="cpi-dot ' + (idx === 0 ? 'active' : 'locked') + '" style="' + (idx === 0 ? 'background:' + color : '') + '"></div>' +
      '<div class="cpi-name">' + escHtml(topic.title) + '</div>' +
      '<div class="cpi-bar-wrap"><div class="cpi-bar" style="width:' + (idx === 0 ? '45' : '0') + '%;background:' + color + '"></div></div>' +
      '<div class="cpi-status">' + (idx === 0 ? 'Study' : 'Queued') + '</div>';
    row.addEventListener('click', function () {
      loadTopicLesson(topic.title, true);
    });
    list.appendChild(row);
  });
}

function renderFullCurriculum(curriculum, color) {
  const container = document.getElementById('fullCurriculumList');
  container.innerHTML = '';

  curriculum.phases.forEach(function (phase) {
    const phaseEl = document.createElement('div');
    phaseEl.innerHTML = '<div style="font-family:\'Cormorant Garamond\',serif;font-size:18px;font-weight:700;color:var(--ink);padding:16px 0 10px;border-bottom:1px solid var(--border);display:flex;align-items:center;gap:10px;"><span style="color:' + color + ';font-style:italic;">' + escHtml(phase.num) + '</span> ' + escHtml(phase.title) + ' <span style="margin-left:auto;font-size:12px;color:var(--muted);">' + phase.topic_count + ' topics</span></div>';

    phase.topics.forEach(function (topic) {
      const row = document.createElement('div');
      row.className = 'curr-prog-item';
      row.style.cursor = 'pointer';
      row.innerHTML =
        '<div class="cpi-dot active" style="background:' + color + '"></div>' +
        '<div class="cpi-name">' + escHtml(topic.title) + '</div>' +
        '<div style="margin-left:auto;font-size:12px;color:var(--gold);">Study -></div>';
      row.addEventListener('click', function () {
        loadTopicLesson(topic.title, true);
      });
      phaseEl.appendChild(row);
    });
    container.appendChild(phaseEl);
  });
}

async function loadTopicLesson(topic, switchToLesson) {
  if (!topic) return;
  currentTopic = topic;
  if (switchToLesson) switchTabById('lesson');

  const lessonTitle = topic.replace(/(\w+)\s(.+)/, '$1 <em>$2</em>');
  document.getElementById('lessonTitle').innerHTML = lessonTitle;
  document.getElementById('lessonConceptTitle').textContent = topic;
  document.getElementById('continueTitle').textContent = topic;

  document.getElementById('lesson-text-pane').innerHTML = '<div style="font-size:13px;color:var(--muted);">Loading lesson content...</div>';
  document.getElementById('lesson-code-pane').innerHTML = '<div style="font-size:13px;color:var(--muted);">Generating code walkthrough...</div>';
  document.getElementById('lesson-visual-pane').innerHTML = '<div style="font-size:13px;color:var(--muted);">Generating visual explanation...</div>';
  document.getElementById('lesson-audio-pane').innerHTML = '<div style="font-size:13px;color:var(--muted);">Generating audio-style summary...</div>';

  const requestExplain = async function (kind) {
    const data = await apiJson('/api/topic/explain', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        topic: topic,
        level: currentLevel,
        explanation_type: kind
      })
    });
    return data.content || '';
  };

  try {
    const results = await Promise.all([
      requestExplain('written'),
      requestExplain('code'),
      requestExplain('visual'),
      requestExplain('audio')
    ]);

    document.getElementById('lesson-text-pane').innerHTML =
      '<div style="font-family:\'Cormorant Garamond\',serif;font-size:22px;font-weight:700;color:var(--ink);margin-bottom:12px;">' + escHtml(topic) + '</div>' +
      '<div style="font-size:14px;line-height:1.9;color:var(--ink-mid);">' + textToHtml(results[0]) + '</div>';

    document.getElementById('lesson-code-pane').innerHTML =
      '<div style="font-size:12px;color:var(--muted);margin-bottom:14px;">AI-generated Python for this topic:</div>' +
      '<pre style="background:#f4f8f4;border:1px solid #d0e8d0;border-left:2px solid var(--gold);padding:16px;overflow:auto;white-space:pre-wrap;font-family:Consolas,monospace;font-size:13px;line-height:1.7;color:#1a5e35;">' + escHtml(results[1]) + '</pre>';

    document.getElementById('lesson-visual-pane').innerHTML =
      '<div style="font-family:\'Cormorant Garamond\',serif;font-size:24px;font-style:italic;color:var(--gold);margin-bottom:8px;">Visual Breakdown</div>' +
      '<div style="font-size:14px;line-height:1.8;color:var(--ink-mid);text-align:left;max-width:760px;margin:0 auto;">' + textToHtml(results[2]) + '</div>';

    document.getElementById('lesson-audio-pane').innerHTML =
      '<div style="font-family:\'Cormorant Garamond\',serif;font-size:24px;font-style:italic;color:var(--gold);margin-bottom:8px;">Audio Lesson Script</div>' +
      '<div style="font-size:14px;line-height:1.8;color:var(--ink-mid);text-align:left;max-width:760px;margin:0 auto;">' + textToHtml(results[3]) + '</div>';
  } catch (err) {
    document.getElementById('lesson-text-pane').innerHTML =
      '<div style="font-size:14px;color:#b84444;">Unable to load this topic right now. Please try again.</div>';
  }
}

function closeDashboard() {
  document.getElementById('dashboardScreen').classList.remove('open');
  document.body.style.overflow = '';
}

function switchTab(tabId, navEl) {
  ['overview', 'lesson', 'curriculum', 'activity', 'profile', 'achievements', 'leaderboard'].forEach(function (id) {
    const el = document.getElementById('tab-' + id);
    if (el) el.style.display = id === tabId ? 'block' : 'none';
  });
  document.querySelectorAll('.db-nav-item').forEach(function (n) { n.classList.remove('active'); });
  if (navEl) navEl.classList.add('active');
}

function switchTabById(tabId) {
  const navMap = { overview: 0, curriculum: 1, lesson: 2, activity: 3, profile: 4, achievements: 5, leaderboard: 6 };
  const items = document.querySelectorAll('.db-nav-item');
  switchTab(tabId, items[navMap[tabId]]);
  document.getElementById('dashboardScreen').scrollTop = 0;
}

function switchLessonTab(tab) {
  ['text', 'code', 'visual', 'audio'].forEach(function (t) {
    document.getElementById('lesson-' + t + '-pane').style.display = t === tab ? 'block' : 'none';
    const btn = document.getElementById('lt-' + t);
    btn.style.borderColor = t === tab ? 'var(--gold)' : 'var(--border)';
    btn.style.color = t === tab ? 'var(--gold)' : 'var(--muted)';
    btn.style.background = t === tab ? 'var(--gold-bg)' : 'transparent';
  });
  if (tab === 'visual') setTimeout(function () { drawLoss(5); }, 50);
}

function drawLoss(val) {
  document.getElementById('lrLabel').textContent = (val / 100).toFixed(2);
  const c = document.getElementById('lossCanvas');
  if (!c) return;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, c.width, c.height);
  ctx.strokeStyle = '#e5e1da';
  ctx.lineWidth = 1;
  for (let x = 0; x < c.width; x += 50) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, c.height);
    ctx.stroke();
  }
  ctx.strokeStyle = '#b8922a';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  const lr = val / 100;
  for (let i = 0; i <= c.width; i++) {
    const t = i / c.width;
    const y = c.height * 0.85 * Math.exp(-lr * 6 * t) * Math.abs(Math.cos(lr * 2 * t * Math.PI)) + c.height * 0.05;
    if (i === 0) ctx.moveTo(i, y);
    else ctx.lineTo(i, y);
  }
  ctx.stroke();
}

function toggleAudio(btn) {
  btn.textContent = btn.textContent === '||' || btn.textContent === '|| ' ? '>' : '||';
}

function openSignIn(mode) {
  document.getElementById('authModal').classList.add('open');
  document.body.style.overflow = 'hidden';
  switchAuthMode(mode || 'signin');
}

function closeAuth() {
  document.getElementById('authModal').classList.remove('open');
  document.body.style.overflow = '';
}

function switchAuthMode(mode) {
  const isSignIn = mode === 'signin';
  document.getElementById('authTitle').textContent = isSignIn ? 'Welcome back' : 'Create your account';
  document.getElementById('authSubtitle').textContent = isSignIn ? 'Sign in to continue your learning journey.' : 'Join LearnSphere and start learning ML your way.';
  document.getElementById('authSubmitBtn').textContent = isSignIn ? 'Sign In ->' : 'Create Account ->';
  document.getElementById('authSwitchText').innerHTML = isSignIn
    ? 'New to LearnSphere? <span class="auth-switch-link" onclick="switchAuthMode(\'signup\')">Create an account</span>'
    : 'Already have an account? <span class="auth-switch-link" onclick="switchAuthMode(\'signin\')">Sign in</span>';
  document.getElementById('authNameRow').style.display = isSignIn ? 'none' : 'grid';
  document.getElementById('authForgot').style.display = isSignIn ? 'block' : 'none';
  document.getElementById('authDivider').style.display = 'flex';
  document.querySelectorAll('.auth-tab').forEach(function (t) { t.classList.remove('active'); });
  document.querySelector('.auth-tab[data-mode="' + mode + '"]').classList.add('active');
}

document.querySelector('.nav-signin').addEventListener('click', function (e) {
  e.preventDefault();
  openSignIn('signin');
});

document.querySelector('.btn-nav-cta').addEventListener('click', function (e) {
  e.preventDefault();
  openSignIn('signup');
});
