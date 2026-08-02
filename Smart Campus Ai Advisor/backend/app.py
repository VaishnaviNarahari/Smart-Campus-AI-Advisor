from flask import Flask, request, jsonify, send_from_directory, session, redirect, Response
from flask_cors import CORS
import json
import os
import re
from pathlib import Path
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)
app.secret_key = 'smartcampus2024'

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR.parent / 'datasets'
PDF_DIR = BASE_DIR.parent / 'pdfs'
USER_STORE = BASE_DIR.parent / 'users.json'

ALLOWED_DATASET_UPLOADS = {
    'academic_data.json',
    'eamcet_cutoffs.json',
    'branch_recommendations.json'
}

BRANCH_ALIASES = {
    'cse': 'CSE',
    'aiml': 'AIML',
    'it': 'IT',
    'ece': 'ECE',
    'eee': 'EEE',
    'mechanical': 'Mechanical',
    'civil': 'Civil',
    'chemical': 'Chemical'
}

YEAR_ALIASES = {
    '1st': '1st Year',
    'first': '1st Year',
    '2nd': '2nd Year',
    'second': '2nd Year',
    '3rd': '3rd Year',
    'third': '3rd Year',
    '4th': '4th Year',
    'fourth': '4th Year'
}


# Load datasets
def load_data():
    global academic_data, cutoffs, recommendations
    with open(DATASET_DIR / 'academic_data.json', encoding='utf-8') as f:
        academic_data = json.load(f)
    with open(DATASET_DIR / 'eamcet_cutoffs.json', encoding='utf-8') as f:
        cutoffs = json.load(f)
    with open(DATASET_DIR / 'branch_recommendations.json', encoding='utf-8') as f:
        recommendations = json.load(f)


load_data()


def load_users():
    if not USER_STORE.exists():
        return {}
    with open(USER_STORE, encoding='utf-8') as f:
        return json.load(f)


def save_users(users):
    with open(USER_STORE, 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=2)


def create_user_account(username, password, role, users_file=None):
    users = load_users() if users_file is None else json.loads(users_file.read_text(encoding='utf-8')) if users_file.exists() else {}
    if username in users:
        return False
    users[username] = {'password': password, 'role': role}
    if users_file is None:
        save_users(users)
    else:
        users_file.write_text(json.dumps(users, indent=2), encoding='utf-8')
    return True


@app.route('/')
def index():
    if 'user' not in session:
        return send_from_directory('../frontend', 'login.html')
    if session['role'] == 'admin':
        return send_from_directory('../frontend', 'admin.html')
    return send_from_directory('../frontend', 'student.html')


@app.route('/login', methods=['POST'])
def login():
    data = request.json or {}
    username = data.get('username')
    password = data.get('password')
    mode = data.get('mode', 'login')
    role = data.get('role', 'student')

    if username == 'admin' and password == 'admin':
        session['user'] = username
        session['role'] = 'admin'
        return jsonify({'success': True, 'role': 'admin'})

    users = load_users()
    if mode == 'signup':
        if not username or not password:
            return jsonify({'success': False, 'message': 'Please enter a username and password'}), 400
        if role not in {'student', 'admin'}:
            return jsonify({'success': False, 'message': 'Invalid role selected'}), 400
        if create_user_account(username, password, role):
            session['user'] = username
            session['role'] = role
            return jsonify({'success': True, 'role': role, 'message': 'Account created successfully'})
        return jsonify({'success': False, 'message': 'Username already exists'})

    if username in users and users[username].get('password') == password:
        session['user'] = username
        session['role'] = users[username].get('role', 'student')
        return jsonify({'success': True, 'role': session['role']})

    return jsonify({'success': False, 'message': 'Invalid credentials'})


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


@app.route('/datasets/<filename>')
def get_dataset(filename):
    if 'user' not in session or session['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    return send_from_directory(str(DATASET_DIR), filename)


@app.route('/pdf-list')
def list_pdfs():
    pdf_files = sorted([name for name in os.listdir(PDF_DIR) if name.lower().endswith('.pdf')]) if PDF_DIR.exists() else []
    return jsonify({'pdfs': pdf_files})


@app.route('/knowledge-base')
def knowledge_base():
    pdfs = sorted([name for name in os.listdir(PDF_DIR) if name.lower().endswith('.pdf')]) if PDF_DIR.exists() else []
    docs = [{'name': name, 'url': f'/pdfs/{name}'} for name in pdfs]
    return jsonify({
        'documents': docs,
        'datasets': [
            {'name': 'Academic data', 'file': 'academic_data.json'},
            {'name': 'EAMCET cutoffs', 'file': 'eamcet_cutoffs.json'},
            {'name': 'Branch recommendations', 'file': 'branch_recommendations.json'}
        ],
        'summary': {
            'pdfCount': len(docs),
            'datasetCount': 3,
            'branches': list(BRANCH_ALIASES.values())
        }
    })


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'user' not in session or session['role'] != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file was uploaded'}), 400

    file = request.files['file']
    if not file or not file.filename:
        return jsonify({'success': False, 'message': 'Please choose a JSON or PDF file'}), 400

    filename = secure_filename(file.filename)
    if filename.endswith('.json'):
        if filename not in ALLOWED_DATASET_UPLOADS:
            allowed_files = ', '.join(sorted(ALLOWED_DATASET_UPLOADS))
            return jsonify({'success': False, 'message': f'Only these JSON files can be replaced: {allowed_files}'}), 400

        try:
            uploaded_content = file.read().decode('utf-8')
            parsed_json = json.loads(uploaded_content)
        except UnicodeDecodeError:
            return jsonify({'success': False, 'message': 'The uploaded JSON file must be UTF-8 encoded'}), 400
        except json.JSONDecodeError as exc:
            return jsonify({'success': False, 'message': f'Invalid JSON: {exc.msg}'}), 400

        dataset_path = DATASET_DIR / filename
        with open(dataset_path, 'w', encoding='utf-8') as f:
            json.dump(parsed_json, f, indent=2)

        load_data()
        return jsonify({'success': True, 'message': f'{filename} uploaded successfully'})

    if filename.endswith('.pdf'):
        PDF_DIR.mkdir(parents=True, exist_ok=True)
        pdf_path = PDF_DIR / filename
        file.save(pdf_path)
        return jsonify({'success': True, 'message': f'{filename} uploaded successfully. Students can now access it through the AI assistant.'})

    return jsonify({'success': False, 'message': 'Only JSON and PDF files are allowed'}), 400


@app.route('/chat', methods=['POST'])
def chat():
    data = request.json or {}
    query = (data.get('query') or '').strip()
    profile = data.get('profile', {})

    query_lower = query.lower()
    if any(keyword in query_lower for keyword in ['syllabus', 'notes', 'timetable', 'schedule', 'exam', 'resource', 'pdf', 'study material', 'material']):
        response = handle_academic_query(query)
    elif any(keyword in query_lower for keyword in ['rank', 'college', 'admission', 'predict']):
        response = handle_admission_query(query, profile)
    else:
        response = "I can help with academic support, timetable lookup, branch guidance, and EAMCET predictions. Try asking for a syllabus, notes, timetable, or college suggestions."

    return jsonify({'response': response})


def extract_query_context(query):
    query_lower = query.lower()
    branch = None
    year = None

    for alias, canonical in BRANCH_ALIASES.items():
        if alias in query_lower:
            branch = canonical
            break

    year_match = re.search(r'(1st|2nd|3rd|4th|first|second|third|fourth)\s*(year|yr)?', query_lower)
    if year_match:
        year = YEAR_ALIASES.get(year_match.group(1), year_match.group(1).capitalize() + ' Year')

    if 'syllabus' in query_lower:
        intent = 'syllabus'
    elif any(keyword in query_lower for keyword in ['notes', 'study material', 'material']):
        intent = 'notes'
    elif any(keyword in query_lower for keyword in ['timetable', 'schedule', 'time table']):
        intent = 'timetable'
    elif 'exam' in query_lower:
        intent = 'exam'
    elif any(keyword in query_lower for keyword in ['resource', 'pdf', 'material', 'study']):
        intent = 'resources'
    else:
        intent = 'general'

    return {'branch': branch, 'year': year, 'intent': intent, 'query': query_lower}


def get_pdf_links_for_context(context):
    pdfs = []
    if PDF_DIR.exists():
        pdfs = sorted([name for name in os.listdir(PDF_DIR) if name.lower().endswith('.pdf')])

    matching = []
    for name in pdfs:
        lowered = name.lower().replace('.pdf', '')
        if context['branch'] and context['branch'].lower() in lowered:
            matching.append(name)
        elif context['intent'] in {'syllabus', 'notes', 'resources'} and any(keyword in lowered for keyword in ['syllabus', 'notes', 'resource', 'study', 'material']):
            matching.append(name)
        elif context['branch'] is None and any(keyword in lowered for keyword in ['cse', 'aiml', 'it', 'ece', 'eee', 'mechanical', 'civil', 'chemical']):
            matching.append(name)

    if not matching and pdfs:
        matching = pdfs[:3]
    return matching


def render_pdf_links(context):
    links = get_pdf_links_for_context(context)
    if not links:
        return ''
    items = ''.join([f"<li><a href='/pdfs/{name}' target='_blank'>{name}</a></li>" for name in links])
    return f"<div><strong>Related knowledge-base documents:</strong><ul>{items}</ul></div>"


def handle_academic_query(query):
    context = extract_query_context(query)
    query_lower = context['query']
    branch = context['branch']
    year = context['year']
    intent = context['intent']

    if intent == 'timetable':
        detected_branch = branch or detect_branch(query_lower)
        detected_year = year or None
        if detected_branch and detected_year and detected_branch in academic_data.get('college_timetables', {}) and detected_year in academic_data['college_timetables'][detected_branch]:
            timetable = academic_data['college_timetables'][detected_branch][detected_year]
            table_html = f"<h3>{detected_branch} {detected_year} Timetable</h3><table><tr><th>Day</th><th>Schedule</th></tr>"
            for day, subjects in timetable.items():
                table_html += f"<tr><td>{day}</td><td>{', '.join(subjects)}</td></tr>"
            table_html += '</table>'
            return table_html + '<br>' + render_pdf_links(context)
        if detected_branch:
            return f"I can help with the timetable for {detected_branch}. Please include the year such as 1st, 2nd, 3rd, or 4th to view the schedule."
        return "Please specify the branch and year, for example: 'CSE 2nd year timetable' or 'ECE 3rd year schedule'."

    if intent == 'exam':
        return f"Exam schedule:<br>{json.dumps(academic_data.get('exams', {}), indent=2)}"

    if branch and branch in academic_data.get('branch_info', {}):
        branch_data = academic_data['branch_info'][branch]
        if intent == 'syllabus':
            response = f"<strong>{branch}</strong> syllabus overview:<br>{', '.join(branch_data.get('syllabus', []))}"
        elif intent == 'notes':
            response = f"<strong>{branch}</strong> study notes:<br>{branch_data.get('notes', 'No notes available yet.')}"
        else:
            response = f"<strong>{branch}</strong> resources:<br>{', '.join(branch_data.get('resources', []))}"
        return response + '<br>' + render_pdf_links(context)

    subject = 'Mathematics'
    for subj in academic_data.get('subjects', {}):
        if subj.lower() in query_lower:
            subject = subj
            break

    subject_data = academic_data.get('subjects', {}).get(subject, {})
    if intent == 'syllabus':
        response = f"<strong>{subject}</strong> syllabus overview:<br>{', '.join(subject_data.get('syllabus', []))}"
    elif intent == 'notes':
        response = f"<strong>{subject}</strong> study notes:<br>{subject_data.get('notes', 'No notes available yet.')}"
    else:
        response = f"<strong>{subject}</strong> resources:<br>{', '.join(subject_data.get('resources', []))}"

    return response + '<br>' + render_pdf_links(context)


def detect_branch(query_lower):
    for alias, canonical in BRANCH_ALIASES.items():
        if alias in query_lower:
            return canonical
    return None


def handle_admission_query(query, profile):
    rank = profile.get('rank')
    if rank is None:
        rank = profile.get('rank_value')
    if rank is not None:
        return predict_colleges(rank)
    return "Please provide your EAMCET rank for a more accurate prediction."


@app.route('/predict', methods=['POST'])
def predict():
    data = request.json or {}
    rank = data.get('rank')
    age = data.get('age')
    gender = data.get('gender')
    income = data.get('income')
    category = data.get('category')
    if rank is None:
        return jsonify({'error': 'Rank required'}), 400

    colleges = predict_colleges(rank)
    branches = suggest_branches(rank, gender, income)
    scholarship_info = calculate_scholarship(category, income, gender)

    return jsonify({
        'profile': {
            'rank': rank,
            'age': age,
            'gender': gender,
            'income': income,
            'category': category
        },
        'branches': branches,
        'colleges': colleges,
        'scholarship': scholarship_info
    })


def suggest_branches(rank, gender, income):
    if rank <= 10000:
        branches = ['CSE', 'AIML', 'IT', 'ECE']
    elif rank <= 17000:
        branches = ['ECE', 'IT', 'EEE', 'Mechanical']
    elif rank <= 24000:
        branches = ['Mechanical', 'Civil', 'Chemical', 'EEE']
    else:
        branches = ['Civil', 'Chemical', 'EEE']

    if gender == 'Female' and 'EEE' not in branches:
        branches.insert(0, 'EEE')
    if income is not None and income < 200000 and 'Civil' not in branches:
        branches.append('Civil')
    return branches


def predict_colleges(rank):
    year = '2023'
    possible = {}
    for branch, colleges in cutoffs[year].items():
        ranked_colleges = []
        for college, cutoff in colleges.items():
            if rank <= cutoff:
                status = 'Likely'
            elif rank <= cutoff + 3000:
                status = 'Borderline'
            else:
                continue
            ranked_colleges.append({
                'college': college,
                'cutoff': cutoff,
                'status': status,
                'distance': abs(rank - cutoff)
            })
        ranked_colleges.sort(key=lambda item: (item['distance'], item['cutoff']))
        if ranked_colleges:
            possible[branch] = ranked_colleges[:5]
    return possible


def calculate_scholarship(category, income, gender):
    eligible = False
    details = 'Not eligible for special fee reimbursement based on provided profile.'
    if income is not None and income < 200000:
        if category in ['SC', 'ST']:
            eligible = True
            details = 'Eligible for fee reimbursement under reserved category support.'
        elif category == 'BC' and income < 150000:
            eligible = True
            details = 'Eligible for fee reimbursement under BC income criteria.'
        elif gender == 'Female':
            eligible = True
            details = 'Eligible for fee reimbursement with additional support for female students.'
    return {'eligible': eligible, 'details': details}


@app.route('/recommend', methods=['POST'])
def recommend():
    data = request.json or {}
    interests = data.get('interests', [])
    recs = []
    for interest in interests:
        if interest in recommendations:
            recs.extend(recommendations[interest])
    return jsonify({'recommendations': list(set(recs))})


@app.route('/scholarship', methods=['POST'])
def scholarship():
    data = request.json or {}
    category = data.get('category')
    income = data.get('income')
    gender = data.get('gender')
    eligible = False
    if income and income < 200000:
        if category in ['SC', 'ST']:
            eligible = True
        elif category == 'BC' and income < 150000:
            eligible = True
        elif gender == 'Female' and income < 200000:
            eligible = True
    return jsonify({'eligible': eligible, 'details': 'Fee reimbursement available for eligible categories with income criteria'})


@app.route('/pdfs/<filename>')
def get_pdf(filename):
    safe_name = secure_filename(filename)
    pdf_path = PDF_DIR / safe_name
    if not pdf_path.exists() or not pdf_path.is_file():
        return jsonify({'error': 'PDF not found'}), 404
    return send_from_directory(str(PDF_DIR), safe_name, as_attachment=False)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
