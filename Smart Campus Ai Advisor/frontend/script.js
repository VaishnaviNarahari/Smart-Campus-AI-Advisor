const chatArea = document.getElementById('chat-area');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const rankForm = document.getElementById('rank-form');
const interestForm = document.getElementById('interest-form');
const predictionResults = document.getElementById('prediction-results');
const recommendationResults = document.getElementById('recommendation-results');
const logoutBtn = document.getElementById('logout-btn');
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');

let profile = {};

// Tab switching
tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        tabBtns.forEach(b => b.classList.remove('active'));
        tabContents.forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
    });
});

// Academic Assistant
sendBtn.addEventListener('click', sendMessage);
chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

async function sendMessage() {
    const query = chatInput.value.trim();
    if (!query) return;
    appendMessage('You: ' + query);
    chatInput.value = '';

    const response = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, profile })
    });
    const data = await response.json();
    appendMessage('AI: ' + data.response);
}

function appendMessage(message) {
    const div = document.createElement('div');
    div.classList.add('chat-message');
    if (message.startsWith('AI: ')) {
        const label = document.createElement('div');
        label.textContent = 'AI:';
        label.classList.add('chat-label');
        const content = document.createElement('div');
        content.innerHTML = message.replace('AI: ', '');
        div.appendChild(label);
        div.appendChild(content);
    } else {
        div.textContent = message;
    }
    chatArea.appendChild(div);
    chatArea.scrollTop = chatArea.scrollHeight;
}

// EAMCET Predictor
rankForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const rank = parseInt(document.getElementById('rank-input').value);
    const age = parseInt(document.getElementById('age-input').value);
    const gender = document.getElementById('gender-input').value;
    const income = parseInt(document.getElementById('income-input').value);
    const category = document.getElementById('category-input').value;
    if (!rank || !age || !income) return;

    predictionResults.innerHTML = '<p>Loading...</p>';
    const response = await fetch('/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rank, age, gender, income, category })
    });
    const data = await response.json();
    displayPredictions(data);
});

function displayPredictions(data) {
    let html = `<h3>Suggested Branches</h3><p>${data.branches.join(', ')}</p>`;
    html += `<h3>Profile Summary</h3><p>Age: ${data.profile.age}, Gender: ${data.profile.gender}, Income: ₹${data.profile.income.toLocaleString()}, Category: ${data.profile.category}</p>`;
    html += '<h3>College Predictions</h3>';
    for (const branch in data.colleges) {
        html += `<h4>${branch}</h4><ul>`;
        data.colleges[branch].forEach(college => {
            html += `<li>${college}</li>`;
        });
        html += '</ul>';
    }
    if (data.scholarship) {
        html += `<h3>Scholarship Eligibility</h3><p>${data.scholarship.eligible ? 'Yes' : 'No'} - ${data.scholarship.details}</p>`;
    }
    predictionResults.innerHTML = html;
}

// Branch Recommender
interestForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const interests = document.getElementById('interests-input').value.split(',').map(i => i.trim().toLowerCase());

    recommendationResults.innerHTML = '<p>Loading...</p>';
    const response = await fetch('/recommend', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ interests })
    });
    const data = await response.json();
    recommendationResults.innerHTML = `<h3>Recommended Branches</h3><p>${data.recommendations.join(', ')}</p>`;
});

// Logout
logoutBtn.addEventListener('click', () => {
    window.location.href = '/logout';
});