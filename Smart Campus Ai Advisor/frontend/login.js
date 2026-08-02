const loginForm = document.getElementById('login-form');
const message = document.getElementById('message');
const toggleMode = document.getElementById('toggle-mode');
const roleSelect = document.getElementById('role');
let mode = 'login';

loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const role = roleSelect ? roleSelect.value : 'student';

    const response = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, mode, role })
    });
    const data = await response.json();
    if (data.success) {
        window.location.href = '/';
    } else {
        message.textContent = data.message;
        message.style.color = 'red';
    }
});

toggleMode.addEventListener('click', () => {
    mode = mode === 'login' ? 'signup' : 'login';
    toggleMode.textContent = mode === 'login' ? 'Create new account' : 'Switch to sign in';
    const submitBtn = loginForm.querySelector('button');
    submitBtn.textContent = mode === 'login' ? 'Sign In' : 'Create Account';
    if (roleSelect) {
        roleSelect.style.display = mode === 'signup' ? 'block' : 'none';
    }
    message.textContent = mode === 'login' ? 'Use your existing credentials.' : 'Choose the role for the new account.';
    message.style.color = '#4338ca';
});