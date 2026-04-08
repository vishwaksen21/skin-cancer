def test_login_patient_success(client):
    response = client.post("/login", data={
        "email": "patient@test.com",
        "password": "password123"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome back" in response.data

def test_login_doctor_success(client):
    response = client.post("/login", data={
        "email": "doctor@test.com",
        "password": "password123"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome back" in response.data

def test_login_failure(client):
    response = client.post("/login", data={
        "email": "patient@test.com",
        "password": "wrongpassword"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data

def test_registration(client, app):
    response = client.post("/register", data={
        "name": "New Patient",
        "email": "new@test.com",
        "password": "mypassword",
        "confirm_password": "mypassword",
        "role": "customer"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Account created!" in response.data
    
    with app.app_context():
        from dermapp.db_models import User
        user = User.query.filter_by(email="new@test.com").first()
        assert user is not None
        assert user.role == "customer"
