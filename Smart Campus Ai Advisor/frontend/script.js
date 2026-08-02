const chatArea = document.getElementById('chat-area');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const rankForm = document.getElementById('rank-form');
const interestForm = document.getElementById('interest-form');
const predictionResults = document.getElementById('prediction-results');
const recommendationResults = document.getElementById('recommendation-results');
const dashboardKnowledge = document.getElementById('dashboard-knowledge');
const logoutBtn = document.getElementById('logout-btn');
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');
const heroButtons = document.querySelectorAll('.secondary-btn');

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

heroButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        const target = btn.dataset.target;
        document.querySelector(`[data-tab="${target}"]`).click();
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

    appendMessage('AI: Thinking...');
    const response = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, profile })
    });
    const data = await response.json();
    const last = chatArea.lastElementChild;
    if (last && last.textContent.includes('Thinking')) {
        last.remove();
    }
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

    profile = { rank, age, gender, income, category };
    predictionResults.innerHTML = '<p>Loading predictions...</p>';
    const response = await fetch('/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rank, age, gender, income, category })
    });
    const data = await response.json();
    displayPredictions(data);
});

function displayPredictions(data) {
    let html = `<div class="result-card"><h3>Suggested branches</h3><p>${data.branches.join(', ')}</p></div>`;
    html += `<div class="result-card"><h3>Profile snapshot</h3><p>Age: ${data.profile.age}, Gender: ${data.profile.gender}, Income: ₹${Number(data.profile.income).toLocaleString()}, Category: ${data.profile.category}</p></div>`;
    html += '<div class="result-card"><h3>College predictions</h3>';
    for (const branch in data.colleges) {
        html += `<h4>${branch}</h4><ul>`;
        data.colleges[branch].forEach(college => {
            html += `<li><strong>${college.college}</strong> — cutoff ${college.cutoff} (${college.status})</li>`;
        });
        html += '</ul>';
    }
    html += '</div>';
    if (data.scholarship) {
        html += `<div class="result-card"><h3>Scholarship eligibility</h3><p>${data.scholarship.eligible ? 'Yes' : 'No'} — ${data.scholarship.details}</p></div>`;
    }
    predictionResults.innerHTML = html;
}

// Branch Recommender
interestForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const interests = document.getElementById('interests-input').value.split(',').map(i => i.trim().toLowerCase());

    recommendationResults.innerHTML = '<p>Loading recommendations...</p>';
    const response = await fetch('/recommend', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ interests })
    });
    const data = await response.json();
    const branches = data.recommendations.length ? data.recommendations.join(', ') : 'No strong match found yet';
    recommendationResults.innerHTML = `<div class="result-card"><h3>Recommended branches</h3><p>${branches}</p></div>`;
});

async function loadKnowledgeSummary() {
    try {
        const response = await fetch('/knowledge-base');
        const data = await response.json();
        const docs = data.documents || [];
        dashboardKnowledge.innerHTML = `
            <p>${data.summary.pdfCount} PDF documents available</p>
            <p>${data.summary.datasetCount} datasets connected</p>
            <ul>${docs.slice(0, 4).map(doc => `<li><a href="${doc.url}" target="_blank">${doc.name}</a></li>`).join('')}</ul>
        `;
    } catch (error) {
        dashboardKnowledge.innerHTML = '<p>Knowledge base is loading.</p>';
    }
}

// Logout
logoutBtn.addEventListener('click', () => {
    window.location.href = '/logout';
});

loadKnowledgeSummary();