async function postJSON(url, data){
  const res = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(data),
    credentials: 'same-origin'
  });
  return res.json().catch(()=>({}));
}

const signupForm = document.getElementById('signup-form');
const signupResult = document.getElementById('signup-result');
const loginForm = document.getElementById('login-form');
const loginResult = document.getElementById('login-result');
const whoamiBtn = document.getElementById('whoami');
const whoamiResult = document.getElementById('whoami-result');

signupForm.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const fd = new FormData(signupForm);
  const data = Object.fromEntries(fd.entries());
  const r = await postJSON('/api/users', data);
  signupResult.textContent = r.success ? 'User created' : (r.message || 'Error');
});

loginForm.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const fd = new FormData(loginForm);
  const data = Object.fromEntries(fd.entries());
  const r = await postJSON('/api/users/login', data);
  loginResult.textContent = r.success ? 'Logged in' : (r.message || 'Error');
});

whoamiBtn.addEventListener('click', async ()=>{
  const res = await fetch('/api/users/me', {credentials:'same-origin'});
  if (res.status === 200) {
    const json = await res.json();
    whoamiResult.textContent = JSON.stringify(json, null, 2);
  } else {
    whoamiResult.textContent = 'Not logged in';
  }
});
