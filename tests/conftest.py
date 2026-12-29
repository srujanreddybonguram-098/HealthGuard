import pytest
from datetime import date, timedelta
from app import create_app
from app.config import TestConfig
from app.models import db, User, MotherProfile, Pregnancy, ChildProfile, HealthcareFacility
from app.services.vaccination_engine import seed_vaccine_reference_schedule, generate_child_vaccination_schedule

@pytest.fixture(scope="session")
def app():
    """Create test application instance with in-memory database."""
    test_app = create_app(TestConfig)
    with test_app.app_context():
        db.create_all()
        seed_vaccine_reference_schedule()
        yield test_app
        db.drop_all()

@pytest.fixture
def client(app):
    """Test HTTP client."""
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

@pytest.fixture
def test_mother_user_id(app):
    """Fixture providing user ID of a registered mother."""
    with app.app_context():
        user = User.query.filter_by(username="test_mother").first()
        if not user:
            user = User(
                username="test_mother",
                email="test_mother@example.com",
                full_name="Priya Sharma",
                role="mother_guardian"
            )
            user.set_password("secret123")
            db.session.add(user)
            db.session.flush()

            mother_prof = MotherProfile(
                user_id=user.id,
                village="Test Village",
                district="Hyderabad"
            )
            db.session.add(mother_prof)
            db.session.commit()
        return user.id

@pytest.fixture
def test_health_worker_id(app):
    """Fixture providing user ID of a health worker."""
    with app.app_context():
        user = User.query.filter_by(username="test_anm").first()
        if not user:
            user = User(
                username="test_anm",
                email="test_anm@example.com",
                full_name="Sister Rekha (ANM)",
                role="health_worker"
            )
            user.set_password("secret123")
            db.session.add(user)
            db.session.commit()
        return user.id

