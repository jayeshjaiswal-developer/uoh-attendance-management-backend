from app import create_app, db
from app.models import Admin
from werkzeug.security import generate_password_hash

app = create_app()

def seed_admin():
    """Initializes the database and creates the default admin if it doesn't exist."""
    with app.app_context():
        db.create_all()
        
        admin_email = "admin@uni.com"
        admin = Admin.query.filter_by(email=admin_email).first()
        
        if not admin:
            print("Creating default admin account...")
            hashed_pw = generate_password_hash("admin001@", method='pbkdf2:sha256')
            new_admin = Admin(
                email=admin_email,
                password=hashed_pw
            )
            db.session.add(new_admin)
            db.session.commit()
            print("Admin account created successfully.")
        else:
            print("Admin account already exists.")

if __name__ == '__main__':
    seed_admin()
    port = 5000
    print(f"Backend started on http://127.0.0.1:{port}")
    app.run(debug=True, port=port)