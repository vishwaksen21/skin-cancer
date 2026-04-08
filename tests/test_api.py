import io

def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}

def test_unauthorized_api_predict(client):
    # Predict requires login, so it should redirect (302) or 401
    response = client.post("/api/predict", data={})
    assert response.status_code in [302, 401]

def test_report_access_denied(client):
    # Should redirect
    response = client.get("/api/report/1")
    assert response.status_code in [302, 401]
