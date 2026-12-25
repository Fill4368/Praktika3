from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Customer(db.Model):
    __tablename__ = "customers"
    customer_id = db.Column(db.Integer, primary_key=True)
    last_name = db.Column(db.String(100), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True)

    phones = db.relationship("CustomerPhone", backref="customer",
                             cascade="all, delete-orphan")
    addresses = db.relationship("Address", backref="customer",
                                cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="customer", lazy="dynamic")


class CustomerPhone(db.Model):
    __tablename__ = "customer_phones"
    phone_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer,
                            db.ForeignKey("customers.customer_id", ondelete="CASCADE"),
                            nullable=False)
    phone = db.Column(db.String(20), nullable=False)


class Address(db.Model):
    __tablename__ = "addresses"
    address_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer,
                            db.ForeignKey("customers.customer_id", ondelete="CASCADE"),
                            nullable=False)
    address_text = db.Column(db.String(200), nullable=False)


class Book(db.Model):
    __tablename__ = "books"
    book_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)

    def is_available(self, qty: int = 1) -> bool:
        return self.stock is not None and self.stock >= qty


class Order(db.Model):
    __tablename__ = "orders"
    order_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer,
                            db.ForeignKey("customers.customer_id"),
                            nullable=False)
    address_id = db.Column(db.Integer,
                           db.ForeignKey("addresses.address_id"),
                           nullable=False)
    order_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    payment_method = db.Column(db.String(20), nullable=False, default="Карта")
    status = db.Column(db.String(20), nullable=False, default="Ожидание")

    items = db.relationship("OrderItem", backref="order",
                            cascade="all, delete-orphan")
    payment = db.relationship("Payment", backref="order", uselist=False,
                              cascade="all, delete-orphan")

    @property
    def total(self):
        return sum(float(i.unit_price) * i.quantity for i in self.items)


class OrderItem(db.Model):
    __tablename__ = "order_items"
    order_item_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer,
                         db.ForeignKey("orders.order_id", ondelete="CASCADE"),
                         nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.book_id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)

    book = db.relationship("Book")


class Payment(db.Model):
    __tablename__ = "payments"
    payment_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer,
                         db.ForeignKey("orders.order_id", ondelete="CASCADE"),
                         nullable=False)
    method = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    paid_at = db.Column(db.DateTime, nullable=True)


class User(db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    customer_id = db.Column(db.Integer,
                            db.ForeignKey("customers.customer_id"),
                            nullable=True)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)