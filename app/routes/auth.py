from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from werkzeug.security import check_password_hash
from app.models import Admin, Faculty, Student
from app import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    print("Method invoked: login()")
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"msg": "Missing email or password"}), 400

    user = Admin.query.filter_by(email=email).first()
    role = "admin"

    if not user:
        user = Faculty.query.filter_by(email=email).first()
        role = "faculty"

    if not user:
        user = Student.query.filter_by(email=email).first()
        role = "student"

    if not user or not check_password_hash(user.password, password):
        return jsonify({"msg": "Invalid email or password"}), 401

    additional_claims = {"role": role}
    access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)

    user_data = {
        "id": user.id,
        "email": user.email,
        "role": role,
        "full_name": getattr(user, 'full_name', 'Administrator')
    }

    return jsonify({
        "access_token": access_token,
        "user": user_data
    }), 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    user_id = get_jwt_identity()
    claims = get_jwt()
    role = claims.get('role')

    user = None
    if role == 'admin':
        user = Admin.query.get(user_id)
    elif role == 'faculty':
        user = Faculty.query.get(user_id)
    elif role == 'student':
        user = Student.query.get(user_id)

    if not user:
        return jsonify({"msg": "User not found"}), 404

    return jsonify({
        "id": user.id,
        "email": user.email,
        "role": role,
        "full_name": getattr(user, 'full_name', 'Administrator')
    }), 200