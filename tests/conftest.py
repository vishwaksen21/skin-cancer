import pytest
import os
import shutil
from dermapp import create_app
from dermapp.extensions import db
from dermapp.db_models import User
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    UPLOAD_FOLDER = "/tmp/dermapp_test_uploads"
    # Mock model config
    ACTIVE_MODEL = "test_model"
    MODEL_PATHS = {"test_model": "mock_path"}
    ENABLE_TTA = False
    ENABLE_ENSEMBLE = False

@pytest.fixture
def app():
    app = create_app(TestConfig)
    
    if os.path.exists(TestConfig.UPLOAD_FOLDER):
        shutil.rmtree(TestConfig.UPLOAD_FOLDER)
    os.makedirs(TestConfig.UPLOAD_FOLDER)

    with app.app_context():
        db.create_all()
        # Create test users
        patient = User(name="Test Patient", email="patient@test.com", role="customer")
        patient.set_password("password123")
        doctor = User(name="Test Doctor", email="doctor@test.com", role="doctor")
        doctor.set_password("password123")
        db.session.add(patient)
        db.session.add(doctor)
        db.session.commit()
    
    yield app

    # Cleanup
    if os.path.exists(TestConfig.UPLOAD_FOLDER):
        shutil.rmtree(TestConfig.UPLOAD_FOLDER)

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()
