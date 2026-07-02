from flask import Flask, request, jsonify, send_from_directory, session, redirect, url_for, render_template_string
from flask_cors import CORS
import json
import os
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)
app.secret_key = 'smartcampus2024'  # Change in production

# Load datasets
def load_data():
    global academic_data, cutoffs, recommendations
    base_path = os.path.dirname(__file__)
    with open(os.path.join(base_path, '../datasets/academic_data.json')) as f:
        academic_data = json.load(f)
    with open(os.path.join(base_path, '../datasets/eamcet_cutoffs.json')) as f:
        cutoffs = json.load(f)
    with open(os.path.join(base_path, '../datasets/branch_recommendations.json')) as f:
        recommendations = json.load(f)

load_data()

ALLOWED_DATASET_UPLOADS = {
    'academic_data.json',
    'eamcet_cutoffs.json',
    'branch_recommendations.json'
}

@app.route('/')
def index():
    if 'user' not in session:
        return send_from_directory('../frontend', 'login.html')
    if session['role'] == 'admin':
        return send_from_directory('../frontend', 'admin.html')
    else:
        return send_from_directory('../frontend', 'student.html')

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    if username == 'admin' and password == 'admin':
        session['user'] = username
        session['role'] = 'admin'
        return jsonify({'success': True, 'role': 'admin'})
    elif username == 'student' and password == 'student':
        session['user'] = username
        session['role'] = 'student'
        return jsonify({'success': True, 'role': 'student'})
    return jsonify({'success': False, 'message': 'Invalid credentials'})

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/datasets/<filename>')
def get_dataset(filename):
    if 'user' not in session or session['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    return send_from_directory('../datasets', filename)

@app.route('/pdf-list')
def list_pdfs():
    if 'user' not in session or session['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    base_path = os.path.dirname(__file__)
    pdf_dir = os.path.join(base_path, '../pdfs')
    pdf_files = []

    if os.path.isdir(pdf_dir):
        pdf_files = sorted(
            [name for name in os.listdir(pdf_dir) if name.lower().endswith('.pdf')]
        )

    return jsonify({'pdfs': pdf_files})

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

    base_path = os.path.dirname(__file__)
    if filename.endswith('.json'):
        if filename not in ALLOWED_DATASET_UPLOADS:
            allowed_files = ', '.join(sorted(ALLOWED_DATASET_UPLOADS))
            return jsonify({
                'success': False,
                'message': f'Only these JSON files can be replaced: {allowed_files}'
            }), 400

        try:
            uploaded_content = file.read().decode('utf-8')
            parsed_json = json.loads(uploaded_content)
        except UnicodeDecodeError:
            return jsonify({'success': False, 'message': 'The uploaded JSON file must be UTF-8 encoded'}), 400
        except json.JSONDecodeError as exc:
            return jsonify({'success': False, 'message': f'Invalid JSON: {exc.msg}'}), 400

        dataset_path = os.path.join(base_path, '../datasets', filename)
        with open(dataset_path, 'w', encoding='utf-8') as f:
            json.dump(parsed_json, f, indent=2)

        load_data()
        return jsonify({'success': True, 'message': f'{filename} uploaded successfully'})

    if filename.endswith('.pdf'):
        pdf_path = os.path.join(base_path, '../pdfs', filename)
        file.save(pdf_path)
        return jsonify({
            'success': True,
            'message': f'{filename} uploaded successfully. You can open it at /pdfs/{filename}'
        })

    return jsonify({'success': False, 'message': 'Only JSON and PDF files are allowed'}), 400

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    query = data.get('query', '').lower()
    profile = data.get('profile', {})

    if 'syllabus' in query or 'notes' in query or 'timetable' in query:
        # Academic query
        response = handle_academic_query(query)
    elif 'rank' in query or 'college' in query or 'admission' in query:
        # Admission query
        response = handle_admission_query(query, profile)
    else:
        response = "I'm sorry, I can help with academic queries or admission guidance. Please provide more details."

    return jsonify({'response': response})

def handle_academic_query(query):
    query_lower = query.lower()
    if 'syllabus' in query_lower:
        branch = detect_branch(query_lower)
        if branch and branch in academic_data.get('branch_info', {}):
            return f"Syllabus for {branch}: {', '.join(academic_data['branch_info'][branch]['syllabus'])} <br> <a href='/pdfs/{branch}.pdf' target='_blank'>Download Syllabus PDF</a>"
        subject = 'Mathematics'  # Default, or parse
        for subj in academic_data['subjects']:
            if subj.lower() in query_lower:
                subject = subj
                break
        return f"Syllabus for {subject}: {', '.join(academic_data['subjects'][subject]['syllabus'])} <br> <a href='/pdfs/{subject}.pdf' target='_blank'>Download Syllabus PDF</a>"
    elif 'notes' in query_lower or 'study' in query_lower:
        branch = detect_branch(query_lower)
        if branch and branch in academic_data.get('branch_info', {}):
            return academic_data['branch_info'][branch]['notes'] + f"<br> <a href='/pdfs/{branch}.pdf' target='_blank'>Download Notes PDF</a>"
        subject = 'Mathematics'
        for subj in academic_data['subjects']:
            if subj.lower() in query_lower:
                subject = subj
                break
        return academic_data['subjects'][subject]['notes'] + f"<br> <a href='/pdfs/{subject}.pdf' target='_blank'>Download Notes PDF</a>"
    elif 'timetable' in query_lower or 'schedule' in query_lower:
        # Check for branch and year
        branch = None
        year = None
        branches = ['cse', 'aiml', 'it', 'ece', 'eee', 'mechanical', 'civil', 'chemical']
        for b in branches:
            if b in query_lower:
                branch = b.upper() if b in ['ece', 'eee', 'aiml', 'it'] else ('CSE' if b == 'cse' else 'Mechanical' if b == 'mechanical' else 'Civil' if b == 'civil' else 'Chemical')
                break
        for y in ['1st', '2nd', '3rd', '4th']:
            if y in query_lower:
                year = y + ' Year'
                break
        if branch and year and branch in academic_data['college_timetables'] and year in academic_data['college_timetables'][branch]:
            timetable = academic_data['college_timetables'][branch][year]
            table_html = f"<h3>{branch} {year} Timetable</h3><table border='1' style='border-collapse: collapse; width: 100%;'><tr><th>Day</th><th>Schedule</th></tr>"
            for day, subjects in timetable.items():
                table_html += f"<tr><td>{day}</td><td>{', '.join(subjects)}</td></tr>"
            table_html += "</table>"
            return table_html
        else:
            return "Please specify branch (CSE/AIML/IT/ECE/EEE/Mechanical/Civil/Chemical) and year (1st/2nd/3rd/4th) for timetable. E.g., 'CSE 2nd year timetable'"
    elif 'exam' in query_lower:
        return f"Exam Schedule:\n{json.dumps(academic_data['exams'], indent=2)}"
    elif 'resource' in query_lower or 'resources' in query_lower:
        branch = detect_branch(query_lower)
        if branch and branch in academic_data.get('branch_info', {}):
            return f"Resources for {branch}: {', '.join(academic_data['branch_info'][branch]['resources'])} <br> <a href='/pdfs/{branch}.pdf' target='_blank'>Download Resources PDF</a>"
        subject = 'Mathematics'
        for subj in academic_data['subjects']:
            if subj.lower() in query_lower:
                subject = subj
                break
        return f"Resources for {subject}: {', '.join(academic_data['subjects'][subject]['resources'])} <br> <a href='/pdfs/{subject}.pdf' target='_blank'>Download Resources PDF</a>"
    return "Please specify what academic information you need (syllabus, notes, timetable with branch and year, exams, resources)."

def detect_branch(query_lower):
    branches = ['cse', 'aiml', 'it', 'ece', 'eee', 'mechanical', 'civil', 'chemical']
    for b in branches:
        if b in query_lower:
            if b in ['cse', 'aiml', 'it', 'ece', 'eee']:
                return b.upper()
            return b.capitalize()
    return None


def handle_admission_query(query, profile):
    rank = profile.get('rank')
    if rank:
        return predict_colleges(rank)
    return "Please provide your EAMCET rank for prediction."

@app.route('/predict', methods=['POST'])
def predict():
    data = request.json
    rank = data.get('rank')
    age = data.get('age')
    gender = data.get('gender')
    income = data.get('income')
    category = data.get('category')
    if not rank:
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
    year = '2023'  # Latest
    possible = {}
    for branch, colleges in cutoffs[year].items():
        for college, cutoff in colleges.items():
            if rank <= cutoff:
                if branch not in possible:
                    possible[branch] = []
                possible[branch].append(college)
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
    data = request.json
    interests = data.get('interests', [])
    recs = []
    for interest in interests:
        if interest in recommendations:
            recs.extend(recommendations[interest])
    return jsonify({'recommendations': list(set(recs))})

@app.route('/scholarship', methods=['POST'])
def scholarship():
    data = request.json
    category = data.get('category')
    income = data.get('income')
    gender = data.get('gender')
    # Telangana EAMCET: Fee reimbursement for SC/ST/OBC with family income < 2 lakhs
    # Additional benefits for girls
    eligible = False
    if income and income < 200000:
        if category in ['SC', 'ST']:
            eligible = True
        elif category == 'BC' and income < 150000:
            eligible = True
        elif gender == 'Female' and income < 200000:
            eligible = True  # Girls get additional benefits
    return jsonify({'eligible': eligible, 'details': 'Fee reimbursement available for eligible categories with income criteria'})

@app.route('/pdfs/<filename>')
def get_pdf(filename):
    return send_from_directory('../pdfs', filename)

if __name__ == '__main__':
    app.run(debug=True)
