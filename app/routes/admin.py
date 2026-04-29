from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from werkzeug.security import generate_password_hash
from app.models import Student, Faculty, Subject, StudentSubject, FacultySubject, Timetable, Attendance
from app import db
from app.utils.auth_helpers import role_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/dashboard/stats', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_stats():
    total_students = Student.query.count()
    total_faculty = Faculty.query.count()
    total_subjects = Subject.query.count()
    total_classes = Timetable.query.count()

    return jsonify({
        "total_students": total_students,
        "total_faculty": total_faculty,
        "total_subjects": total_subjects,
        "total_classes": total_classes
    }), 200

@admin_bp.route('/students', methods=['POST'])
@jwt_required()
@role_required('admin')
def add_student():
    data = request.get_json()
    
    if Student.query.filter_by(email=data.get('email')).first():
        return jsonify({"msg": "Email already exists"}), 400
    if Student.query.filter_by(roll_number=data.get('roll_number')).first():
        return jsonify({"msg": "Roll number already exists"}), 400

    hashed_pw = generate_password_hash(data.get('password'), method='pbkdf2:sha256')
    
    student = Student(
        full_name=data.get('full_name'),
        roll_number=data.get('roll_number'),
        email=data.get('email'),
        password=hashed_pw,
        degree=data.get('degree'),
        department=data.get('department'),
        year=int(data.get('year')),
        semester=int(data.get('semester'))
    )
    
    db.session.add(student)
    db.session.commit()

    subject_ids = data.get('subject_ids', [])
    for sub_id in subject_ids:
        assoc = StudentSubject(student_id=student.id, subject_id=sub_id)
        db.session.add(assoc)
    
    db.session.commit()
    
    return jsonify({"msg": "Student created successfully"}), 201

@admin_bp.route('/students', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_students():
    dept = request.args.get('department')
    year = request.args.get('year')
    sem = request.args.get('semester')
    search = request.args.get('search')

    query = Student.query

    if dept:
        query = query.filter(Student.department == dept)
    if year:
        query = query.filter(Student.year == int(year))
    if sem:
        query = query.filter(Student.semester == int(sem))
    if search:
        query = query.filter(
            (Student.full_name.ilike(f"%{search}%")) | 
            (Student.roll_number.ilike(f"%{search}%")) | 
            (Student.email.ilike(f"%{search}%"))
        )

    students = query.all()
    output = []
    
    for s in students:
        subs = StudentSubject.query.filter_by(student_id=s.id).all()
        sub_list = []
        for assoc in subs:
            subject = Subject.query.get(assoc.subject_id)
            if subject:
                sub_list.append(subject.course_name)
                
        output.append({
            "id": s.id,
            "full_name": s.full_name,
            "roll_number": s.roll_number,
            "email": s.email,
            "degree": s.degree,
            "department": s.department,
            "year": s.year,
            "semester": s.semester,
            "subjects": sub_list
        })
        
    return jsonify(output), 200

@admin_bp.route('/students/<int:id>', methods=['PUT'])
@jwt_required()
@role_required('admin')
def update_student(id):
    student = Student.query.get_or_404(id)
    data = request.get_json()

    email_check = Student.query.filter_by(email=data.get('email')).first()
    if email_check and email_check.id != id:
        return jsonify({"msg": "Email already exists"}), 400

    roll_check = Student.query.filter_by(roll_number=data.get('roll_number')).first()
    if roll_check and roll_check.id != id:
        return jsonify({"msg": "Roll number already exists"}), 400

    student.full_name = data.get('full_name', student.full_name)
    student.roll_number = data.get('roll_number', student.roll_number)
    student.email = data.get('email', student.email)
    student.degree = data.get('degree', student.degree)
    student.department = data.get('department', student.department)
    student.year = int(data.get('year', student.year))
    student.semester = int(data.get('semester', student.semester))

    if data.get('password'):
        student.password = generate_password_hash(data.get('password'), method='pbkdf2:sha256')

    StudentSubject.query.filter_by(student_id=id).delete()
    subject_ids = data.get('subject_ids', [])
    for sub_id in subject_ids:
        assoc = StudentSubject(student_id=student.id, subject_id=sub_id)
        db.session.add(assoc)

    db.session.commit()
    return jsonify({"msg": "Student updated successfully"}), 200

@admin_bp.route('/students/<int:id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    return jsonify({"msg": "Student deleted successfully"}), 200

@admin_bp.route('/faculty', methods=['POST'])
@jwt_required()
@role_required('admin')
def add_faculty():
    data = request.get_json()
    
    if Faculty.query.filter_by(email=data.get('email')).first():
        return jsonify({"msg": "Email already exists"}), 400

    hashed_pw = generate_password_hash(data.get('password'), method='pbkdf2:sha256')
    
    faculty = Faculty(
        full_name=data.get('full_name'),
        email=data.get('email'),
        password=hashed_pw,
        department=data.get('department')
    )
    
    db.session.add(faculty)
    db.session.commit()

    subject_ids = data.get('subject_ids', [])
    for sub_id in subject_ids:
        assoc = FacultySubject(faculty_id=faculty.id, subject_id=sub_id)
        db.session.add(assoc)
        
    db.session.commit()
    
    return jsonify({"msg": "Faculty created successfully"}), 201

@admin_bp.route('/faculty', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_faculty():
    dept = request.args.get('department')
    search = request.args.get('search')

    query = Faculty.query

    if dept:
        query = query.filter(Faculty.department == dept)
    if search:
        query = query.filter(
            (Faculty.full_name.ilike(f"%{search}%")) | 
            (Faculty.email.ilike(f"%{search}%"))
        )

    faculties = query.all()
    output = []
    
    for f in faculties:
        subs = FacultySubject.query.filter_by(faculty_id=f.id).all()
        sub_list = []
        for assoc in subs:
            subject = Subject.query.get(assoc.subject_id)
            if subject:
                sub_list.append(subject.course_name)
                
        output.append({
            "id": f.id,
            "full_name": f.full_name,
            "email": f.email,
            "department": f.department,
            "subjects": sub_list
        })
        
    return jsonify(output), 200

@admin_bp.route('/faculty/<int:id>', methods=['PUT'])
@jwt_required()
@role_required('admin')
def update_faculty(id):
    faculty = Faculty.query.get_or_404(id)
    data = request.get_json()

    email_check = Faculty.query.filter_by(email=data.get('email')).first()
    if email_check and email_check.id != id:
        return jsonify({"msg": "Email already exists"}), 400

    faculty.full_name = data.get('full_name', faculty.full_name)
    faculty.email = data.get('email', faculty.email)
    faculty.department = data.get('department', faculty.department)

    if data.get('password'):
        faculty.password = generate_password_hash(data.get('password'), method='pbkdf2:sha256')

    FacultySubject.query.filter_by(faculty_id=id).delete()
    subject_ids = data.get('subject_ids', [])
    for sub_id in subject_ids:
        assoc = FacultySubject(faculty_id=faculty.id, subject_id=sub_id)
        db.session.add(assoc)

    db.session.commit()
    return jsonify({"msg": "Faculty updated successfully"}), 200

@admin_bp.route('/faculty/<int:id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
def delete_faculty(id):
    faculty = Faculty.query.get_or_404(id)
    db.session.delete(faculty)
    db.session.commit()
    return jsonify({"msg": "Faculty deleted successfully"}), 200

@admin_bp.route('/subjects', methods=['POST'])
@jwt_required()
@role_required('admin')
def add_subject():
    data = request.get_json()
    
    if Subject.query.filter_by(course_code=data.get('course_code')).first():
        return jsonify({"msg": "Course code already exists"}), 400
        
    subject = Subject(
        course_code=data.get('course_code'),
        course_name=data.get('course_name'),
        subject_type=data.get('subject_type')
    )
    
    db.session.add(subject)
    db.session.commit()
    return jsonify({"msg": "Subject added successfully"}), 201

@admin_bp.route('/subjects', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_subjects():
    search = request.args.get('search')
    query = Subject.query

    if search:
        query = query.filter(
            (Subject.course_name.ilike(f"%{search}%")) | 
            (Subject.course_code.ilike(f"%{search}%"))
        )

    subjects = query.all()
    output = []
    for s in subjects:
        output.append({
            "id": s.id,
            "course_code": s.course_code,
            "course_name": s.course_name,
            "subject_type": s.subject_type
        })
    return jsonify(output), 200

@admin_bp.route('/timetable', methods=['POST'])
@jwt_required()
@role_required('admin')
def add_timetable_entry():
    data = request.get_json()
    
    entry = Timetable(
        subject_id=data.get('subject_id'),
        faculty_id=data.get('faculty_id'),
        day=data.get('day'),
        start_time=data.get('start_time'),
        end_time=data.get('end_time'),
        room=data.get('room'),
        status='active'
    )
    
    db.session.add(entry)
    db.session.commit()
    
    return jsonify({"msg": "Timetable entry added successfully"}), 201