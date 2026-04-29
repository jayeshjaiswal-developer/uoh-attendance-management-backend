import os
import pandas as pd
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app.models import Faculty, Subject, FacultySubject, Timetable, Attendance, Student, StudentSubject
from app import db
from app.utils.auth_helpers import role_required
from app.config import Config

faculty_bp = Blueprint('faculty', __name__)

@faculty_bp.route('/dashboard', methods=['GET'])
@jwt_required()
@role_required('faculty')
def get_faculty_dashboard():
    faculty_id = get_jwt_identity()
    today = datetime.now().strftime('%A')
    
    all_classes = Timetable.query.filter_by(faculty_id=faculty_id).all()
    total_classes = len(all_classes)
    active_classes = len([c for c in all_classes if c.status == 'active'])
    cancelled_classes = len([c for c in all_classes if c.status == 'cancelled'])
    
    today_classes_objs = Timetable.query.filter_by(faculty_id=faculty_id, day=today).all()
    today_classes = []
    
    for c in today_classes_objs:
        sub = Subject.query.get(c.subject_id)
        today_classes.append({
            "id": c.id,
            "day": c.day,
            "time": f"{c.start_time} - {c.end_time}",
            "course": sub.course_name if sub else "Unknown",
            "course_code": sub.course_code if sub else "",
            "room": c.room,
            "status": c.status
        })
        
    return jsonify({
        "stats": {
            "total_classes": total_classes,
            "active_classes": active_classes,
            "cancelled_classes": cancelled_classes
        },
        "today_classes": today_classes
    }), 200

@faculty_bp.route('/timetable', methods=['GET'])
@jwt_required()
@role_required('faculty')
def get_faculty_timetable():
    faculty_id = get_jwt_identity()
    timetable_objs = Timetable.query.filter_by(faculty_id=faculty_id).all()
    
    result = []
    for entry in timetable_objs:
        sub = Subject.query.get(entry.subject_id)
        result.append({
            "id": entry.id,
            "subject_id": entry.subject_id,
            "course_code": sub.course_code if sub else "",
            "course_name": sub.course_name if sub else "",
            "day": entry.day,
            "start_time": entry.start_time,
            "end_time": entry.end_time,
            "room": entry.room,
            "status": entry.status
        })
    return jsonify(result), 200

@faculty_bp.route('/timetable/<int:id>/status', methods=['PATCH'])
@jwt_required()
@role_required('faculty')
def toggle_class_status(id):
    faculty_id = get_jwt_identity()
    entry = Timetable.query.filter_by(id=id, faculty_id=faculty_id).first_or_404()
    
    data = request.get_json()
    new_status = data.get('status')
    
    if new_status in ['active', 'cancelled']:
        entry.status = new_status
        db.session.commit()
        return jsonify({"msg": f"Class status updated to {new_status}"}), 200
    
    return jsonify({"msg": "Invalid status"}), 400

@faculty_bp.route('/attendance/upload', methods=['POST'])
@jwt_required()
@role_required('faculty')
def upload_attendance():
    if 'file' not in request.files:
        return jsonify({"msg": "No file part"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"msg": "No selected file"}), 400

    file_path = os.path.join(Config.UPLOAD_FOLDER, file.filename)
    file.save(file_path)
    
    try:
        df = pd.read_excel(file_path)
        # Updated required columns
        required_cols = ['roll_number', 'course_code', 'month', 'attended_classes', 'total_classes']
        
        if not all(col in df.columns for col in required_cols):
            return jsonify({"msg": f"Invalid Excel format. Required columns: {', '.join(required_cols)}"}), 400
        
        errors = []
        success_count = 0
        
        for index, row in df.iterrows():
            student = Student.query.filter_by(roll_number=str(row['roll_number'])).first()
            subject = Subject.query.filter_by(course_code=str(row['course_code'])).first()
            
            if not student:
                errors.append(f"Row {index+2}: Student {row['roll_number']} not found.")
                continue
            if not subject:
                errors.append(f"Row {index+2}: Subject {row['course_code']} not found.")
                continue

            attended = int(row['attended_classes'])
            total = int(row['total_classes'])
            
            if total <= 0:
                errors.append(f"Row {index+2}: Total classes must be greater than 0.")
                continue

            # Calculate percentage for backend logic (eligibility)
            calc_percentage = round((attended / total) * 100, 2)

            existing = Attendance.query.filter_by(
                student_id=student.id, 
                subject_id=subject.id, 
                month=str(row['month'])
            ).first()
            
            if existing:
                existing.attended = attended
                existing.total = total
                existing.percentage = calc_percentage
            else:
                new_attendance = Attendance(
                    student_id=student.id,
                    subject_id=subject.id,
                    month=str(row['month']),
                    attended=attended,
                    total=total,
                    percentage=calc_percentage
                )
                db.session.add(new_attendance)
            
            success_count += 1
        
        db.session.commit()
        return jsonify({"msg": f"Successfully processed {success_count} records.", "errors": errors}), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": f"Error: {str(e)}"}), 500
    finally:
        if os.path.exists(file_path): os.remove(file_path)

@faculty_bp.route('/subjects', methods=['GET'])
@jwt_required()
@role_required('faculty')
def get_faculty_assigned_subjects():
    faculty_id = get_jwt_identity()
    assocs = FacultySubject.query.filter_by(faculty_id=faculty_id).all()
    
    result = []
    for a in assocs:
        sub = Subject.query.get(a.subject_id)
        if sub:
            result.append({
                "id": sub.id,
                "course_code": sub.course_code,
                "course_name": sub.course_name
            })
    return jsonify(result), 200