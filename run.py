import os
from app import create_app
from app.models import db, User
from scripts.seed_data import seed_database

app = create_app()

@app.cli.command("init-db")
def init_db_command():
    """Create all database tables."""
    with app.app_context():
        db.create_all()
        print("Database tables created.")

@app.cli.command("seed-db")
def seed_db_command():
    """Seed reference vaccines, verified facilities, and demo data."""
    seed_database()

if __name__ == "__main__":
    # Ensure tables and initial seed data exist
    with app.app_context():
        db.create_all()
        if User.query.count() == 0:
            print("First run detected. Seeding initial reference and demo healthcare data...")
            seed_database()

    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    print("\n=======================================================")
    print("HealthGuard Mobile Healthcare Application Running")
    print(f"URL: http://localhost:{port}")
    print("Demo Accounts:")
    print("   - Mother:         mother / password123")
    print("   - Health Worker:  worker / password123")
    print("   - Administrator:  admin / password123")
    print("=======================================================\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
