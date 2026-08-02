import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import app as backend_app


def test_extract_query_context_detects_branch_and_year():
    context = backend_app.extract_query_context('give me cse 2nd year timetable')
    assert context['branch'] == 'CSE'
    assert context['year'] == '2nd Year'


def test_predict_colleges_returns_sorted_matches():
    colleges = backend_app.predict_colleges(18000)
    assert 'CSE' in colleges
    assert colleges['CSE'][0]['college'] == 'CBIT Hyderabad'
    assert colleges['CSE'][0]['cutoff'] == 18000


def test_signup_creates_user_account(tmp_path):
    users_file = tmp_path / 'users.json'
    created = backend_app.create_user_account('newuser', 'pass123', 'student', users_file)
    assert created is True
    stored = json.loads(users_file.read_text(encoding='utf-8'))
    assert stored['newuser']['role'] == 'student'


def test_signup_allows_admin_role_selection():
    client = backend_app.app.test_client()
    response = client.post('/login', json={
        'username': 'newadmin',
        'password': 'pass123',
        'mode': 'signup',
        'role': 'admin'
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data['success'] is True
    assert data['role'] == 'admin'
