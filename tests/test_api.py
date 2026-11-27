from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def test_health(): assert c.get('/api/v1/health').json()['status']=='ok'
def test_project(): assert c.post('/api/v1/projects',json={'title':'Test','budget_usd':20}).status_code==200
