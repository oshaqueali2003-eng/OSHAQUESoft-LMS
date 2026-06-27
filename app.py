# ============================================
# OSHAQUESOFT LMS - COMPLETE COLLEGE ERP SYSTEM
# Fully Functional - No Errors - Cloud Based
# ============================================

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
import json
import os
from werkzeug.utils import secure_filename
from datetime import datetime
import csv
from io import BytesIO, StringIO

app = Flask(__name__)
app.secret_key = "erp_secret_key_2026_strong"
app.config['UPLOAD_FOLDER'] = 'static/images'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Create required folders
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('static', exist_ok=True)

# ============================================
# DATA HANDLING FUNCTIONS
# ============================================

def load_data():
    with open('data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

def save_data(data):
    with open('data.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def login_required(roles=None):
    def decorator(f):
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if roles and session.get('role') not in roles:
                return "Access Denied", 403
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        data = load_data()
        
        user = next((u for u in data['users'] if u['username'] == username and u['password'] == password), None)
        
        if not user:
            student = next((s for s in data['students'] if s.get('username') == username and s.get('password') == password), None)
            if student:
                user = {
                    'id': student['roll'],
                    'username': student['username'],
                    'password': student['password'],
                    'role': 'student',
                    'class': student['class'],
                    'section': student.get('section', 'A'),
                    'student_roll': student['roll'],
                    'name': student['name']
                }
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['class'] = user.get('class', 'All')
            session['section'] = user.get('section', 'A')
            session['name'] = user.get('name', user['username'])
            if user['role'] == 'student':
                session['student_roll'] = user.get('student_roll', user['username'])
            return redirect(url_for('dashboard'))
        
        return render_template('login.html', error="Invalid username or password")
    return render_template('login.html', error=None)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required()
def dashboard():
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    
    students = data['students']
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    elif role == 'student':
        student_roll = session.get('student_roll')
        students = [s for s in students if s['roll'] == student_roll]
    
    classes = data.get('classes', [])
    teachers = data.get('teachers', [])
    
    return render_template('index.html', 
                          students=students, 
                          role=role, 
                          classes=classes,
                          teachers=teachers,
                          username=session['username'],
                          name=session.get('name', session['username']))

# ============================================
# API ROUTES FOR FRONTEND
# ============================================

@app.route('/api/students')
@login_required()
def api_students():
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    students = data['students']
    
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    elif role == 'student':
        student_roll = session.get('student_roll')
        students = [s for s in students if s['roll'] == student_roll]
    
    return jsonify(students)

@app.route('/api/classes')
@login_required()
def api_classes():
    data = load_data()
    return jsonify(data.get('classes', []))

@app.route('/api/teachers')
@login_required(roles=['admin'])
def api_teachers():
    data = load_data()
    return jsonify(data.get('teachers', []))

@app.route('/api/subjects/<class_name>')
@login_required()
def api_subjects(class_name):
    data = load_data()
    for cls in data.get('classes', []):
        if cls['name'] == class_name:
            return jsonify(cls.get('subjects', []))
    return jsonify([])

@app.route('/api/sections/<class_name>')
@login_required()
def api_sections(class_name):
    data = load_data()
    for cls in data.get('classes', []):
        if cls['name'] == class_name:
            return jsonify(cls.get('sections', ['A', 'B', 'C']))
    return jsonify(['A', 'B', 'C'])

@app.route('/api/all_students')
@login_required(roles=['admin'])
def api_all_students():
    data = load_data()
    return jsonify(data['students'])

# ============================================
# CLASS MANAGEMENT (ADMIN ONLY)
# ============================================

@app.route('/add_class', methods=['POST'])
@login_required(roles=['admin'])
def add_class():
    data = load_data()
    name = request.form['name']
    code = request.form['code']
    subjects = request.form['subjects'].split(',')
    sections = request.form['sections'].split(',')
    fees = int(request.form['fees'])
    
    classes = data.get('classes', [])
    new_id = max([c['id'] for c in classes]) + 1 if classes else 1
    
    classes.append({
        "id": new_id,
        "name": name,
        "code": code,
        "subjects": [s.strip() for s in subjects],
        "sections": [s.strip() for s in sections],
        "fees": fees,
        "created_at": datetime.now().strftime('%Y-%m-%d')
    })
    data['classes'] = classes
    save_data(data)
    return jsonify({"success": True})

@app.route('/edit_class', methods=['POST'])
@login_required(roles=['admin'])
def edit_class():
    data = load_data()
    class_id = int(request.form['class_id'])
    name = request.form['name']
    code = request.form['code']
    subjects = request.form['subjects'].split(',')
    sections = request.form['sections'].split(',')
    fees = int(request.form['fees'])
    
    for cls in data['classes']:
        if cls['id'] == class_id:
            cls['name'] = name
            cls['code'] = code
            cls['subjects'] = [s.strip() for s in subjects]
            cls['sections'] = [s.strip() for s in sections]
            cls['fees'] = fees
            break
    save_data(data)
    return jsonify({"success": True})

@app.route('/delete_class', methods=['POST'])
@login_required(roles=['admin'])
def delete_class():
    data = load_data()
    class_id = int(request.form['class_id'])
    class_name = None
    
    for cls in data['classes']:
        if cls['id'] == class_id:
            class_name = cls['name']
            break
    
    if class_name:
        data['classes'] = [c for c in data['classes'] if c['id'] != class_id]
        data['students'] = [s for s in data['students'] if s['class'] != class_name]
        save_data(data)
        return jsonify({"success": True})
    
    return jsonify({"success": False}), 404

# ============================================
# TEACHER MANAGEMENT (ADMIN ONLY)
# ============================================

@app.route('/add_teacher', methods=['POST'])
@login_required(roles=['admin'])
def add_teacher():
    data = load_data()
    username = request.form['username']
    name = request.form['name']
    teacher_class = request.form['class']
    email = request.form['email']
    phone = request.form['phone']
    password = request.form.get('password', 'teacher123')
    
    teachers = data.get('teachers', [])
    users = data.get('users', [])
    
    new_id = max([t['id'] for t in teachers]) + 1 if teachers else 1
    
    teachers.append({
        "id": new_id,
        "username": username,
        "name": name,
        "class": teacher_class,
        "email": email,
        "phone": phone,
        "join_date": datetime.now().strftime('%Y-%m-%d')
    })
    
    users.append({
        "id": len(users) + 1,
        "username": username,
        "password": password,
        "role": "teacher",
        "class": teacher_class
    })
    
    data['teachers'] = teachers
    data['users'] = users
    save_data(data)
    return jsonify({"success": True})

@app.route('/edit_teacher', methods=['POST'])
@login_required(roles=['admin'])
def edit_teacher():
    data = load_data()
    teacher_id = int(request.form['teacher_id'])
    name = request.form['name']
    teacher_class = request.form['class']
    email = request.form['email']
    phone = request.form['phone']
    
    for teacher in data['teachers']:
        if teacher['id'] == teacher_id:
            teacher['name'] = name
            teacher['class'] = teacher_class
            teacher['email'] = email
            teacher['phone'] = phone
            break
    
    for user in data['users']:
        if user['username'] == teacher['username']:
            user['class'] = teacher_class
            break
    
    save_data(data)
    return jsonify({"success": True})

@app.route('/delete_teacher', methods=['POST'])
@login_required(roles=['admin'])
def delete_teacher():
    data = load_data()
    teacher_id = int(request.form['teacher_id'])
    teacher_username = None
    
    for teacher in data['teachers']:
        if teacher['id'] == teacher_id:
            teacher_username = teacher['username']
            break
    
    if teacher_username:
        data['teachers'] = [t for t in data['teachers'] if t['id'] != teacher_id]
        data['users'] = [u for u in data['users'] if u['username'] != teacher_username]
        save_data(data)
        return jsonify({"success": True})
    
    return jsonify({"success": False}), 404

# ============================================
# STUDENT MANAGEMENT (ADMIN ONLY)
# ============================================

@app.route('/add_student', methods=['POST'])
@login_required(roles=['admin'])
def add_student():
    data = load_data()
    roll = request.form['roll']
    name = request.form['name']
    student_class = request.form['class']
    section = request.form.get('section', 'A')
    parent_contact = request.form.get('parent_contact', '')
    address = request.form.get('address', '')
    student_password = request.form.get('student_password', f"{roll}123")
    
    if any(s['roll'] == roll for s in data['students']):
        return "Roll number already exists", 400
    
    class_fees = 85000
    for cls in data.get('classes', []):
        if cls['name'] == student_class:
            class_fees = cls.get('fees', 85000)
            break
    
    image_file = request.files.get('image')
    image_path = ""
    if image_file and image_file.filename:
        filename = secure_filename(f"{roll}_{image_file.filename}")
        image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        image_path = f"/static/images/{filename}"
    
    data['students'].append({
        "roll": roll,
        "name": name,
        "class": student_class,
        "section": section,
        "parent_contact": parent_contact,
        "address": address,
        "admission_date": datetime.now().strftime('%Y-%m-%d'),
        "attendance": {},
        "fees": {"total": class_fees, "paid": 0, "due": class_fees, "transactions": []},
        "marks": {},
        "image": image_path,
        "username": roll,
        "password": student_password
    })
    save_data(data)
    return redirect(url_for('dashboard'))

@app.route('/edit_student', methods=['POST'])
@login_required(roles=['admin'])
def edit_student():
    data = load_data()
    old_roll = request.form['old_roll']
    new_roll = request.form['roll']
    name = request.form['name']
    student_class = request.form['class']
    section = request.form.get('section', 'A')
    parent_contact = request.form.get('parent_contact', '')
    address = request.form.get('address', '')
    
    for student in data['students']:
        if student['roll'] == old_roll:
            if new_roll != old_roll and any(s['roll'] == new_roll for s in data['students']):
                return "Roll number already exists", 400
            student['roll'] = new_roll
            student['name'] = name
            student['class'] = student_class
            student['section'] = section
            student['parent_contact'] = parent_contact
            student['address'] = address
            student['username'] = new_roll
            
            image_file = request.files.get('image')
            if image_file and image_file.filename:
                filename = secure_filename(f"{new_roll}_{image_file.filename}")
                image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                student['image'] = f"/static/images/{filename}"
            break
    save_data(data)
    return redirect(url_for('dashboard'))

@app.route('/delete_student', methods=['POST'])
@login_required(roles=['admin'])
def delete_student():
    data = load_data()
    roll = request.form['roll']
    data['students'] = [s for s in data['students'] if s['roll'] != roll]
    save_data(data)
    return jsonify({"success": True})

# ============================================
# ATTENDANCE MANAGEMENT (ONE MARK PER DAY)
# ============================================

@app.route('/mark_attendance', methods=['POST'])
@login_required(roles=['admin', 'teacher'])
def mark_attendance():
    data = load_data()
    roll = request.form['roll']
    date = request.form['date']
    status = request.form['status']
    
    for student in data['students']:
        if student['roll'] == roll:
            student['attendance'][date] = status
            break
    save_data(data)
    return jsonify({"success": True})

@app.route('/api/attendance_for_date')
@login_required()
def attendance_for_date():
    data = load_data()
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    role = session.get('role')
    user_class = session.get('class')
    students = data['students']
    
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    elif role == 'student':
        student_roll = session.get('student_roll')
        students = [s for s in students if s['roll'] == student_roll]
    
    result = []
    for student in students:
        status = student['attendance'].get(date, 'Not Marked')
        result.append({
            "roll": student['roll'],
            "name": student['name'],
            "status": status
        })
    return jsonify(result)

@app.route('/attendance_already_marked/<date>')
@login_required(roles=['admin', 'teacher'])
def attendance_already_marked(date):
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    students = data['students']
    
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    
    for student in students:
        if date in student['attendance']:
            return jsonify({"marked": True})
    return jsonify({"marked": False})

# ============================================
# FEES MANAGEMENT
# ============================================

@app.route('/api/fees')
@login_required()
def api_fees():
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    student_roll = session.get('student_roll')
    students = data['students']
    
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    elif role == 'student':
        students = [s for s in students if s['roll'] == student_roll]
    
    result = []
    for student in students:
        result.append({
            "roll": student['roll'],
            "name": student['name'],
            "total": student.get('fees', {}).get('total', 0),
            "paid": student.get('fees', {}).get('paid', 0),
            "due": student.get('fees', {}).get('due', 0)
        })
    return jsonify(result)

@app.route('/update_fees', methods=['POST'])
@login_required(roles=['admin'])
def update_fees():
    data = load_data()
    roll = request.form['roll']
    amount = int(request.form['amount'])
    
    for student in data['students']:
        if student['roll'] == roll:
            student['fees']['paid'] += amount
            student['fees']['due'] = student['fees']['total'] - student['fees']['paid']
            if 'transactions' not in student['fees']:
                student['fees']['transactions'] = []
            student['fees']['transactions'].append({
                "date": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "amount": amount,
                "receipt_no": f"RCPT-{roll}-{len(student['fees']['transactions'])+1}"
            })
            break
    save_data(data)
    return jsonify({"success": True, "paid": student['fees']['paid'], "due": student['fees']['due']})

# ============================================
# MARKS MANAGEMENT
# ============================================

@app.route('/api/marks')
@login_required()
def api_marks():
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    student_roll = session.get('student_roll')
    students = data['students']
    
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    elif role == 'student':
        students = [s for s in students if s['roll'] == student_roll]
    
    result = []
    for student in students:
        result.append({
            "roll": student['roll'],
            "name": student['name'],
            "marks": student.get('marks', {})
        })
    return jsonify(result)

@app.route('/update_marks', methods=['POST'])
@login_required(roles=['admin', 'teacher'])
def update_marks():
    data = load_data()
    roll = request.form['roll']
    subject = request.form['subject']
    marks = int(request.form['marks'])
    exam_type = request.form['exam_type']
    
    for student in data['students']:
        if student['roll'] == roll:
            if subject not in student['marks']:
                student['marks'][subject] = {}
            student['marks'][subject][exam_type] = marks
            break
    save_data(data)
    return jsonify({"success": True})

# ============================================
# NOTICE SYSTEM WITH READ RECEIPTS
# ============================================

@app.route('/api/notices')
@login_required()
def api_notices():
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    student_roll = session.get('student_roll')
    notices = data.get('notices', [])
    
    filtered_notices = []
    for notice in notices:
        target = notice.get('target', 'all')
        target_class = notice.get('target_class', '')
        target_roll = notice.get('target_roll', '')
        
        if role == 'admin':
            filtered_notices.append(notice)
        elif role == 'teacher':
            if target == 'all' or target == 'teacher' or (target == 'class' and target_class == user_class):
                filtered_notices.append(notice)
        elif role == 'student':
            if target == 'all' or target == 'student' or (target == 'class' and target_class == user_class) or (target == 'specific' and target_roll == student_roll):
                mark_notice_as_read(notice['id'], student_roll, session.get('name', ''))
                filtered_notices.append(notice)
    
    filtered_notices.sort(key=lambda x: x.get('date', ''), reverse=True)
    return jsonify(filtered_notices)

def mark_notice_as_read(notice_id, student_roll, student_name):
    data = load_data()
    notices = data.get('notices', [])
    for notice in notices:
        if notice['id'] == notice_id:
            if 'read_by' not in notice:
                notice['read_by'] = []
            already_read = False
            for reader in notice['read_by']:
                if reader['roll'] == student_roll:
                    already_read = True
                    break
            if not already_read:
                notice['read_by'].append({
                    "roll": student_roll,
                    "name": student_name,
                    "read_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
            break
    save_data(data)

@app.route('/api/notice_readers/<int:notice_id>')
@login_required(roles=['admin', 'teacher'])
def api_notice_readers(notice_id):
    data = load_data()
    notices = data.get('notices', [])
    for notice in notices:
        if notice['id'] == notice_id:
            return jsonify(notice.get('read_by', []))
    return jsonify([])

@app.route('/add_notice', methods=['POST'])
@login_required(roles=['admin', 'teacher'])
def add_notice():
    data = load_data()
    title = request.form['title']
    content = request.form['content']
    target = request.form['target']
    target_class = request.form.get('target_class', '')
    target_roll = request.form.get('target_roll', '')
    target_name = request.form.get('target_name', '')
    
    notices = data.get('notices', [])
    new_id = max([n.get('id', 0) for n in notices]) + 1 if notices else 1
    
    notice = {
        "id": new_id,
        "title": title,
        "content": content,
        "date": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "author": session['username'],
        "target": target,
        "read_by": []
    }
    
    if target == 'class':
        notice["target_class"] = target_class
    elif target == 'specific':
        notice["target_roll"] = target_roll
        notice["target_name"] = target_name
    
    notices.append(notice)
    data['notices'] = notices
    save_data(data)
    return jsonify({"success": True})

@app.route('/delete_notice', methods=['POST'])
@login_required(roles=['admin', 'teacher'])
def delete_notice():
    data = load_data()
    notice_id = int(request.form['notice_id'])
    notices = data.get('notices', [])
    data['notices'] = [n for n in notices if n['id'] != notice_id]
    save_data(data)
    return jsonify({"success": True})

@app.route('/edit_notice', methods=['POST'])
@login_required(roles=['admin', 'teacher'])
def edit_notice():
    data = load_data()
    notice_id = int(request.form['notice_id'])
    title = request.form['title']
    content = request.form['content']
    target = request.form['target']
    
    for notice in data['notices']:
        if notice['id'] == notice_id:
            notice['title'] = title
            notice['content'] = content
            notice['target'] = target
            notice['date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            break
    save_data(data)
    return jsonify({"success": True})

# ============================================
# COMPLAINT BOX SYSTEM
# ============================================

@app.route('/api/complaints')
@login_required()
def api_complaints():
    data = load_data()
    role = session.get('role')
    student_roll = session.get('student_roll')
    complaints = data.get('complaints', [])
    
    if role == 'student':
        complaints = [c for c in complaints if c.get('student_roll') == student_roll]
    
    complaints.sort(key=lambda x: x.get('date', ''), reverse=True)
    return jsonify(complaints)

@app.route('/add_complaint', methods=['POST'])
@login_required(roles=['student'])
def add_complaint():
    data = load_data()
    title = request.form['title']
    content = request.form['content']
    
    complaints = data.get('complaints', [])
    new_id = max([c.get('id', 0) for c in complaints]) + 1 if complaints else 1
    
    complaints.append({
        "id": new_id,
        "title": title,
        "content": content,
        "date": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "student_roll": session.get('student_roll'),
        "student_name": session.get('name'),
        "class": session.get('class'),
        "status": "Pending",
        "reply": "",
        "replied_by": "",
        "replied_date": ""
    })
    data['complaints'] = complaints
    save_data(data)
    return jsonify({"success": True})

@app.route('/reply_complaint', methods=['POST'])
@login_required(roles=['admin', 'teacher'])
def reply_complaint():
    data = load_data()
    complaint_id = int(request.form['complaint_id'])
    reply = request.form['reply']
    status = request.form['status']
    
    for complaint in data.get('complaints', []):
        if complaint['id'] == complaint_id:
            complaint['reply'] = reply
            complaint['status'] = status
            complaint['replied_by'] = session['username']
            complaint['replied_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            break
    save_data(data)
    return jsonify({"success": True})

# ============================================
# TEACHER COMPLAINT ABOUT STUDENT
# ============================================

@app.route('/add_teacher_complaint', methods=['POST'])
@login_required(roles=['teacher'])
def add_teacher_complaint():
    data = load_data()
    student_roll = request.form['student_roll']
    title = request.form['title']
    content = request.form['content']
    
    # Find student name
    student_name = ""
    for student in data['students']:
        if student['roll'] == student_roll:
            student_name = student['name']
            break
    
    complaints = data.get('complaints', [])
    new_id = max([c.get('id', 0) for c in complaints]) + 1 if complaints else 1
    
    complaints.append({
        "id": new_id,
        "title": f"[Teacher Complaint] {title}",
        "content": content,
        "date": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "student_roll": student_roll,
        "student_name": student_name,
        "class": session.get('class'),
        "teacher_name": session.get('name'),
        "status": "Pending",
        "reply": "",
        "replied_by": "",
        "replied_date": "",
        "type": "teacher_complaint"
    })
    data['complaints'] = complaints
    save_data(data)
    return jsonify({"success": True})

# ============================================
# PASSWORD CHANGE
# ============================================

@app.route('/change_password', methods=['POST'])
@login_required()
def change_password():
    data = load_data()
    old_pass = request.form['old_password']
    new_pass = request.form['new_password']
    
    for user in data['users']:
        if user['id'] == session['user_id'] and user['password'] == old_pass:
            user['password'] = new_pass
            save_data(data)
            return jsonify({"success": True})
    
    for student in data['students']:
        if student.get('username') == session['username'] and student.get('password') == old_pass:
            student['password'] = new_pass
            save_data(data)
            return jsonify({"success": True})
    
    return jsonify({"success": False}), 400

# ============================================
# REPORTS & ANALYTICS
# ============================================

@app.route('/api/attendance_percentage')
@login_required()
def attendance_percentage():
    data = load_data()
    role = session.get('role')
    user_class = session.get('class')
    students = data['students']
    
    if role == 'teacher':
        students = [s for s in students if s['class'] == user_class]
    elif role == 'student':
        student_roll = session.get('student_roll')
        students = [s for s in students if s['roll'] == student_roll]
    
    result = []
    for student in students:
        total = len(student['attendance'])
        present = sum(1 for status in student['attendance'].values() if status == 'Present')
        absent = sum(1 for status in student['attendance'].values() if status == 'Absent')
        leave = sum(1 for status in student['attendance'].values() if status == 'Leave')
        percentage = (present / total * 100) if total > 0 else 0
        result.append({
            "roll": student['roll'],
            "name": student['name'],
            "class": student['class'],
            "section": student.get('section', 'A'),
            "present": present,
            "absent": absent,
            "leave": leave,
            "total": total,
            "percentage": round(percentage, 2)
        })
    
    return jsonify(result)

@app.route('/export_csv/<report_type>')
@login_required(roles=['admin'])
def export_csv(report_type):
    data = load_data()
    
    output = StringIO()
    writer = csv.writer(output)
    
    if report_type == 'students':
        writer.writerow(['Roll', 'Name', 'Class', 'Section', 'Parent Contact', 'Address', 'Admission Date', 'Fees Paid (PKR)', 'Fees Due (PKR)'])
        for s in data['students']:
            writer.writerow([
                s['roll'], s['name'], s['class'], s.get('section', ''),
                s.get('parent_contact', ''), s.get('address', ''),
                s.get('admission_date', ''), s.get('fees', {}).get('paid', 0), s.get('fees', {}).get('due', 0)
            ])
    elif report_type == 'attendance':
        writer.writerow(['Roll', 'Name', 'Class', 'Section', 'Present Days', 'Absent Days', 'Leave Days', 'Total Days', 'Percentage'])
        for s in data['students']:
            total = len(s['attendance'])
            present = sum(1 for status in s['attendance'].values() if status == 'Present')
            absent = sum(1 for status in s['attendance'].values() if status == 'Absent')
            leave = sum(1 for status in s['attendance'].values() if status == 'Leave')
            percentage = (present / total * 100) if total > 0 else 0
            writer.writerow([s['roll'], s['name'], s['class'], s.get('section', ''), present, absent, leave, total, round(percentage, 2)])
    elif report_type == 'fees':
        writer.writerow(['Roll', 'Name', 'Class', 'Section', 'Total Fees (PKR)', 'Paid (PKR)', 'Due (PKR)'])
        for s in data['students']:
            writer.writerow([
                s['roll'], s['name'], s['class'], s.get('section', ''),
                s.get('fees', {}).get('total', 85000),
                s.get('fees', {}).get('paid', 0),
                s.get('fees', {}).get('due', 85000)
            ])
    elif report_type == 'complaints':
        writer.writerow(['ID', 'Student', 'Class', 'Title', 'Content', 'Date', 'Status', 'Reply', 'Replied By'])
        for c in data.get('complaints', []):
            writer.writerow([
                c['id'], c['student_name'], c['class'], c['title'], c['content'],
                c['date'], c['status'], c.get('reply', ''), c.get('replied_by', '')
            ])
    else:
        return "Invalid report type", 400
    
    output.seek(0)
    return send_file(
        BytesIO(output.getvalue().encode('utf-8')),
        download_name=f'{report_type}_report_{datetime.now().strftime("%Y%m%d")}.csv',
        as_attachment=True,
        mimetype='text/csv'
    )

@app.route('/api/analytics')
@login_required(roles=['admin'])
def analytics():
    data = load_data()
    total = len(data['students'])
    class_stats = {}
    fees_stats = {"total_fees": 0, "total_paid": 0, "total_due": 0}
    complaint_stats = {"pending": 0, "solved": 0}
    
    for student in data['students']:
        class_name = student['class']
        class_stats[class_name] = class_stats.get(class_name, 0) + 1
        fees_stats["total_fees"] += student.get('fees', {}).get('total', 85000)
        fees_stats["total_paid"] += student.get('fees', {}).get('paid', 0)
        fees_stats["total_due"] += student.get('fees', {}).get('due', 85000)
    
    for complaint in data.get('complaints', []):
        if complaint['status'] == 'Pending':
            complaint_stats['pending'] += 1
        else:
            complaint_stats['solved'] += 1
    
    return jsonify({
        "total_students": total,
        "class_stats": class_stats,
        "fees_stats": fees_stats,
        "complaint_stats": complaint_stats
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)