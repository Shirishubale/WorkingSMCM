const API = 'http://127.0.0.1:8000'; 

const qs = s => document.querySelector(s);

const getToken   = () => localStorage.getItem('token');
const setToken   = t => localStorage.setItem('token', t);
const clearToken = () => localStorage.removeItem('token');

const authDiv = qs('#auth');
const appDiv  = qs('#app');

function showAuth() {
  authDiv.classList.remove('hidden');
  appDiv.classList.add('hidden');
}

function showApp() {
  authDiv.classList.add('hidden');
  appDiv.classList.remove('hidden');
  loadFeed();
}

qs('#toggleLink').onclick = () => {
  qs('#loginForm').classList.add('hidden');
  qs('#signupForm').classList.remove('hidden');
};
qs('#toggleLinkSignup').onclick = () => {
  qs('#signupForm').classList.add('hidden');
  qs('#loginForm').classList.remove('hidden');
};

qs('#signupForm').onsubmit = async e => {
  e.preventDefault();
  try {
    const res = await fetch(API + '/signup/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: qs('#signUser').value,
        email:    qs('#signEmail').value,
        password: qs('#signPass').value
      })
    });
    const data = await res.json();
    if (!res.ok) {
      alert(data.detail || 'Signup failed.');
      return;
    }
    alert('Signup successful! Please log in.');
    qs('#toggleLinkSignup').click();
  } catch {
    alert('Network error during signup.');
  }
};

qs('#loginForm').onsubmit = async e => {
  e.preventDefault();
  try {
    const res = await fetch(API + '/login/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: qs('#loginUser').value,
        password: qs('#loginPass').value
      })
    });
    const data = await res.json();
    if (!res.ok) {
      alert(data.detail === 'Invalid credentials'
        ? 'Wrong username or password.'
        : data.detail || 'Login failed.');
      return;
    }
    setToken(data.access_token);
    showApp();
  } catch {
    alert('Network error during login.');
  }
};

qs('#logoutBtn').onclick = () => {
  clearToken();
  qs('#feed').innerHTML = '';
  showAuth();
};

qs('#postForm').onsubmit = async e => {
  e.preventDefault();
  const text = qs('#postText').value.trim();
  if (!text) {
    alert('Please enter some text to post.');
    return;
  }
  const form = new FormData();
  form.append('text', text);
  if (qs('#postImage').files[0]) {
    form.append('image', qs('#postImage').files[0]);
  }
  try {
    const res = await fetch(API + '/posts/', {
      method: 'POST',
      headers: { 'Authorization': 'Bearer ' + getToken() },
      body: form
    });
    const data = await res.json();
    if (!res.ok) {
      alert(data.detail || 'Failed to post content.');
      return;
    }
    qs('#postText').value = '';
    qs('#postImage').value = '';
    loadFeed();
  } catch {
    alert('Network error posting content.');
  }
};

async function loadFeed() {
  const feed = qs('#feed');
  feed.innerHTML = 'Loading…';
  try {
    const res = await fetch(API + '/posts/', {
      headers: { 'Authorization': 'Bearer ' + getToken() }
    });
    const posts = await res.json();
    if (!res.ok) {
      alert('Failed to load feed.');
      feed.innerHTML = '';
      return;
    }
    if (!posts.length) {
      feed.innerHTML = '<p>No posts yet.</p>';
      return;
    }
    feed.innerHTML = '';
    posts.forEach(p => {
      const d = document.createElement('div');
      d.className = 'feed-item';
      d.innerHTML = `
        <p>${escapeHTML(p.text)}</p>
        ${p.image_path ? `<img src="${API}/${p.image_path}" />` : ''}
        <small>by ${escapeHTML(p.author.username)} on ${new Date(p.created_at).toLocaleString()}</small>
      `;
      feed.appendChild(d);
    });
  } catch {
    alert('Network error loading feed.');
    qs('#feed').innerHTML = '';
  }
}

function escapeHTML(s) {
  return s.replace(/&/g,'&amp;')
          .replace(/</g,'&lt;')
          .replace(/>/g,'&gt;')
          .replace(/"/g,'&quot;');
}

getToken() ? showApp() : showAuth();
