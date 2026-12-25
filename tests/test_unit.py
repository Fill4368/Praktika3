def calculate_cart_total(cart_items):
  return sum(item['price'] * item['qty'] for item in cart_items)

def validate_book_data(title, price, stock):
  return bool(title.strip()) and price > 0 and stock >= 0

def test_cart_total():
  items = [{'price': 550.0, 'qty': 2}, {'price': 490.0, 'qty': 1}]
  assert calculate_cart_total(items) == 1590.0

def test_book_validation():
  assert validate_book_data('1984', 550.0, 15) is True
  assert validate_book_data('', -100.0, 5) is False
