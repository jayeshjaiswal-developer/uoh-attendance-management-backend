from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import Student, Subject, StudentSubject, Timetable, Attendance, Faculty
from app import db
from app.utils.auth_helpers import role_required
from datetime import datetime

student_bp = Blueprint('student', __name__)

@student_bp.route('/profile', methods=['GET'])
@jwt_required()
@role_required('student')
def get_student_profile():
    student_id = get_jwt_identity()
    s = Student.query.get_or_404(student_id)
    
    return jsonify({
        "full_name": s.full_name,
        "roll_number": s.roll_number,
        "email": s.email,
        "degree": s.degree,
        "department": s.department,
        "year": s.year,
        "semester": s.semester
    }), 200

@student_bp.route('/dashboard', methods=['GET'])
@jwt_required()
@role_required('student')
def get_student_dashboard():
    student_id = get_jwt_identity()
    student = Student.query.get_or_404(student_id)
    today = datetime.now().strftime('%A')
    
    assigned_subject_ids = [assoc.subject_id for assoc in StudentSubject.query.filter_by(student_id=student_id).all()]
    
    today_classes_objs = Timetable.query.filter(
        Timetable.subject_id.in_(assigned_subject_ids),
        Timetable.day == today
    ).all()
    
    today_classes = []
    for c in today_classes_objs:
        sub = Subject.query.get(c.subject_id)
        fac = Faculty.query.get(c.faculty_id)
        today_classes.append({
            "id": c.id,
            "time": f"{c.start_time} - {c.end_time}",
            "course_name": sub.course_name if sub else "Unknown",
            "course_code": sub.course_code if sub else "",
            "faculty": fac.full_name if fac else "TBD",
            "room": c.room,
            "status": c.status
        })

    subjects_list = []
    for sid in assigned_subject_ids:
        sub = Subject.query.get(sid)
        if sub:
            subjects_list.append({
                "course_code": sub.course_code,
                "course_name": sub.course_name,
                "type": sub.subject_type
            })

    return jsonify({
        "profile": {
            "full_name": student.full_name,
            "roll_number": student.roll_number,
            "degree": student.degree,
            "department": student.department,
            "year": student.year,
            "semester": student.semester
        },
        "today_classes": today_classes,
        "subjects": subjects_list
    }), 200

@student_bp.route('/timetable', methods=['GET'])
@jwt_required()
@role_required('student')
def get_student_timetable():
    student_id = get_jwt_identity()
    
    assigned_subject_ids = [assoc.subject_id for assoc in StudentSubject.query.filter_by(student_id=student_id).all()]
    
    timetable_entries = Timetable.query.filter(
        Timetable.subject_id.in_(assigned_subject_ids)
    ).all()
    
    result = []
    for entry in timetable_entries:
        sub = Subject.query.get(entry.subject_id)
        fac = Faculty.query.get(entry.faculty_id)
        result.append({
            "id": entry.id,
            "day": entry.day,
            "start_time": entry.start_time,
            "end_time": entry.end_time,
            "course_name": sub.course_name if sub else "",
            "course_code": sub.course_code if sub else "",
            "faculty": fac.full_name if fac else "",
            "room": entry.room,
            "status": entry.status
        })
        
    return jsonify(result), 200

@student_bp.route('/attendance', methods=['GET'])
@jwt_required()
@role_required('student')
def get_student_attendance():
    student_id = get_jwt_identity()
    month = request.args.get('month')
    
    query = Attendance.query.filter_by(student_id=student_id)
    if month:
        query = query.filter_by(month=month)
    else:
        month = datetime.now().strftime('%B')
        query = query.filter_by(month=month)
        
    records = query.all()
    result = []
    for r in records:
        sub = Subject.query.get(r.subject_id)
        result.append({
            "id": r.id,
            "course_code": sub.course_code if sub else "N/A",
            "course_name": sub.course_name if sub else "N/A",
            "month": r.month,
            "attended": r.attended, 
            "total": r.total,       
            "percentage": r.percentage
        })
        
    return jsonify(result), 200

@student_bp.route('/attendance/months', methods=['GET'])
@jwt_required()
@role_required('student')
def get_attendance_months():
    student_id = get_jwt_identity()
    months = db.session.query(Attendance.month).filter_by(student_id=student_id).distinct().all()
    return jsonify([m[0] for m in months]), 200