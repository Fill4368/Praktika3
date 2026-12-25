from app import app

def test_catalog_loads():
  client = app.test_client()
  response = client.get('/catalog')
  assert response.status_code == 200

def test_unauthorized_cart_redirect():
  client = app.test_client()
  response = client.post('/add_to_cart/1')
  assert response.status_code == 302
  assert '/login' in response.location
