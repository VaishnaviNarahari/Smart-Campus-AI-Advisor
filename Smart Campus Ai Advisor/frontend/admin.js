const uploadForm = document.getElementById('upload-form');
const uploadMessage = document.getElementById('upload-message');
const logoutBtn = document.getElementById('logout-btn');
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');

// Tab switching
tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        tabBtns.forEach(b => b.classList.remove('active'));
        tabContents.forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
    });
});

uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    uploadMessage.textContent = 'Uploading...';
    uploadMessage.style.color = '';

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();
        if (data.success) {
            uploadMessage.textContent = data.message;
            uploadMessage.style.color = 'green';
            fileInput.value = '';
            loadDataOverview();
            loadPdfOverview();
            loadAnalytics();
        } else {
            uploadMessage.textContent = data.message || 'Upload failed';
            uploadMessage.style.color = 'red';
        }
    } catch (error) {
        uploadMessage.textContent = 'Upload failed. Please check the server and try again.';
        uploadMessage.style.color = 'red';
    }
});

logoutBtn.addEventListener('click', () => {
    window.location.href = '/logout';
});

async function loadDataOverview() {
    const responses = await Promise.all([
        fetch('/datasets/academic_data.json').then(r => r.json()),
        fetch('/datasets/eamcet_cutoffs.json').then(r => r.json()),
        fetch('/datasets/branch_recommendations.json').then(r => r.json())
    ]);
    const [academic, cutoffs, recs] = responses;
    document.getElementById('data-overview').innerHTML = `
        <div class="result-card">
            <h3>Academic data</h3>
            <p>Subjects: ${Object.keys(academic.subjects || {}).length}</p>
        </div>
        <div class="result-card">
            <h3>EAMCET cutoffs</h3>
            <p>Years: ${Object.keys(cutoffs || {}).length}, Branches: ${Object.keys(cutoffs['2023'] || {}).length}</p>
        </div>
        <div class="result-card">
            <h3>Branch recommendations</h3>
            <p>Interests: ${Object.keys(recs || {}).length}</p>
        </div>
    `;
}

async function loadPdfOverview() {
    const pdfOverview = document.getElementById('pdf-overview');
    try {
        const response = await fetch('/pdf-list');
        const data = await response.json();
        if (!data.pdfs || data.pdfs.length === 0) {
            pdfOverview.innerHTML = '<p>No PDF files uploaded yet.</p>';
            return;
        }
        pdfOverview.innerHTML = `
            <ul class="pdf-list">
                ${data.pdfs.map(pdf => `<li><a href="/pdfs/${encodeURIComponent(pdf)}" target="_blank">${pdf}</a></li>`).join('')}
            </ul>
        `;
    } catch (error) {
        pdfOverview.innerHTML = '<p>Unable to load PDFs right now.</p>';
    }
}

async function loadAnalytics() {
    try {
        const response = await fetch('/knowledge-base');
        const data = await response.json();
        document.getElementById('analytics-pdfs').textContent = `${data.summary.pdfCount} PDFs available`;
    } catch (error) {
        document.getElementById('analytics-pdfs').textContent = '0 PDFs available';
    }
}

loadDataOverview();
loadPdfOverview();
loadAnalytics();
