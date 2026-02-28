async function handleAuthSubmit() {
  const activeTab = document.querySelector('.auth-tab.active');
  const mode = (activeTab && activeTab.dataset.mode) || 'signin';
  const email = document.getElementById('authEmail').value.trim();
  const pass = document.getElementById('authPassword').value.trim();
  const firstName = document.getElementById('authFirstName').value.trim();
  const lastName = document.getElementById('authLastName').value.trim();
  const titleEl = document.getElementById('authSubtitle');
  const submitBtn = document.getElementById('authSubmitBtn');

  document.getElementById('authEmail').style.borderColor = email ? 'var(--border-d)' : '#b84444';
  document.getElementById('authPassword').style.borderColor = pass ? 'var(--border-d)' : '#b84444';
  if (mode === 'signup') {
    document.getElementById('authFirstName').style.borderColor = firstName ? 'var(--border-d)' : '#b84444';
    document.getElementById('authLastName').style.borderColor = lastName ? 'var(--border-d)' : '#b84444';
  }

  if (!email || !pass || (mode === 'signup' && (!firstName || !lastName))) {
    titleEl.textContent = 'Please fill all required fields.';
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = 'Please wait...';
  titleEl.textContent = mode === 'signup' ? 'Creating your account...' : 'Signing you in...';

  const endpoint = mode === 'signup' ? '/api/auth/signup' : '/api/auth/signin';
  const payload = {
    email: email,
    password: pass
  };
  if (mode === 'signup') {
    payload.first_name = firstName;
    payload.last_name = lastName;
  }

  try {
    const resp = await fetch(endpoint, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await resp.json().catch(function () { return {}; });
    if (!resp.ok || !data.ok) {
      if (mode === 'signin' && resp.status === 401) {
        titleEl.textContent = 'Invalid credentials. If this is your first time here, click Sign Up.';
      } else {
        titleEl.textContent = (data && data.error) || 'Authentication failed. Try again.';
      }
      submitBtn.disabled = false;
      submitBtn.textContent = mode === 'signup' ? 'Create Account ->' : 'Sign In ->';
      return;
    }

    document.getElementById('authFormWrap').style.display = 'none';
    document.getElementById('authSuccess').style.display = 'block';
    document.querySelector('.auth-tabs').style.display = 'none';
  } catch (err) {
    titleEl.textContent = 'Unable to connect right now. Please retry.';
    submitBtn.disabled = false;
    submitBtn.textContent = mode === 'signup' ? 'Create Account ->' : 'Sign In ->';
  }
}

['authEmail', 'authPassword', 'authFirstName', 'authLastName'].forEach(function (id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener('keydown', function (evt) {
    if (evt.key === 'Enter') {
      evt.preventDefault();
      handleAuthSubmit();
    }
  });
});
