from datetime import datetime
from config import get_db_connection
from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_practice'


# --- ПУНКТ 3: ОБРАБОТКА ИСКЛЮЧИТЕЛЬНЫХ СИТУАЦИЙ ---
@app.errorhandler(404)
def page_not_found(e):
    flash('Ошибка 404: Запрашиваемая страница не найдена.', 'warning')
    return redirect(url_for('catalog'))


@app.errorhandler(500)
def internal_error(e):
    flash('Произошла внутренняя ошибка приложения. Операция отменена безопасно.', 'danger')
    return redirect(url_for('catalog'))


# --- ПУНКТ 2: БЛОК-СХЕМА 1 (АВТОРИЗАЦИЯ) ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Ошибка: Заполните логин и пароль!', 'danger')
            return render_template('login.html')

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                'SELECT user_id, password_hash, role, customer_id FROM users WHERE username = ?',
                (username,),
            )
            user = cursor.fetchone()
            conn.close()

            if not user:
                flash('Ошибка: Неверный логин', 'danger')
                return render_template('login.html')

            if user.password_hash != password:
                flash('Ошибка: Неверный пароль', 'danger')
                return render_template('login.html')

            session['user_id'] = user.user_id
            session['username'] = username
            session['role'] = user.role
            session['customer_id'] = user.customer_id
            flash(f'Добро пожаловать, {username} (Роль: {user.role})!', 'success')
            return redirect(url_for('catalog'))

        except Exception as e:
            flash(f'Ошибка подключения к БД: {e}', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('login'))


# --- ПУНКТ 2: КАТАЛОГ, ПОИСК, ФИЛЬТРАЦИЯ И СОРТИРОВКА ---
@app.route('/')
@app.route('/catalog')
def catalog():
    search = request.args.get('search', '').strip()
    sort_by = request.args.get('sort', 'title_asc')
    in_stock_only = request.args.get('in_stock') == '1'

    query = 'SELECT book_id, title, author, price, stock FROM books WHERE 1=1'
    params = []

    if search:
        query += ' AND (title LIKE ? OR author LIKE ?)'
        params.extend([f'%{search}%', f'%{search}%'])

    if in_stock_only:
        query += ' AND stock > 0'

    sort_map = {
        'title_asc': 'ORDER BY title ASC',
        'price_asc': 'ORDER BY price ASC',
        'price_desc': 'ORDER BY price DESC',
    }
    query += f" {sort_map.get(sort_by, 'ORDER BY title ASC')}"

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        books = cursor.fetchall()
        conn.close()
    except Exception as e:
        flash(f'Ошибка загрузки каталога: {e}', 'danger')
        books = []

    return render_template(
        'catalog.html',
        books=books,
        search=search,
        sort_by=sort_by,
        in_stock_only=in_stock_only,
    )


# --- ПУНКТ 2: БЛОК-СХЕМА 2 (ДОБАВЛЕНИЕ В КОРЗИНУ) ---
@app.route('/add_to_cart/<int:book_id>', methods=['POST'])
def add_to_cart(book_id):
    if 'user_id' not in session:
        flash('Для добавления товара в корзину необходимо авторизоваться!', 'warning')
        return redirect(url_for('login'))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT book_id, title, price, stock FROM books WHERE book_id = ?',
            (book_id,),
        )
        book = cursor.fetchone()
        conn.close()

        if not book or book.stock <= 0:
            flash('Сообщение: Нет на складе', 'danger')
            return redirect(url_for('catalog'))

        cart = session.get('cart', {})
        str_id = str(book_id)
        if str_id in cart:
            if cart[str_id]['qty'] + 1 > book.stock:
                flash(
                    f'Нельзя добавить больше {book.stock} шт. (ограничение склада)!',
                    'warning',
                )
                return redirect(url_for('catalog'))
            cart[str_id]['qty'] += 1
        else:
            cart[str_id] = {
                'title': book.title,
                'price': float(book.price),
                'qty': 1,
            }

        session['cart'] = cart
        session['cart_total'] = sum(
            item['price'] * item['qty'] for item in cart.values()
        )
        flash(
            f'Книга «{book.title}» добавлена. Сумма корзины: {session["cart_total"]} ₽',
            'success',
        )
    except Exception as e:
        flash(f'Ошибка добавления в корзину: {e}', 'danger')

    return redirect(url_for('catalog'))


# --- ПУНКТ 4: КОРЗИНА И ОФОРМЛЕНИЕ ЗАКАЗА ПОЛЬЗОВАТЕЛЕМ ---
@app.route('/cart')
def view_cart():
    if 'user_id' not in session:
        flash('Сначала войдите в аккаунт.', 'warning')
        return redirect(url_for('login'))

    cart = session.get('cart', {})
    total = sum(item['price'] * item['qty'] for item in cart.values())
    return render_template('cart.html', cart=cart, total=total)


@app.route('/cart/clear', methods=['POST'])
def clear_cart():
    session['cart'] = {}
    session['cart_total'] = 0
    flash('Корзина полностью очищена.', 'info')
    return redirect(url_for('view_cart'))


@app.route('/checkout', methods=['POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cart = session.get('cart', {})
    if not cart:
        flash('Ошибка: Невозможно оформить пустую корзину!', 'danger')
        return redirect(url_for('view_cart'))

    address_text = request.form.get('address', '').strip()
    payment_method = request.form.get('payment_method', 'Карта')

    if not address_text:
        flash('Ошибка: Укажите адрес доставки!', 'danger')
        return redirect(url_for('view_cart'))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        customer_id = session.get('customer_id') or 1

        cursor.execute(
            'INSERT INTO addresses (customer_id, address_text) OUTPUT INSERTED.address_id VALUES (?, ?)',
            (customer_id, address_text),
        )
        address_id = cursor.fetchone()[0]

        cursor.execute(
            'INSERT INTO orders (customer_id, address_id, order_date, payment_method, status) OUTPUT INSERTED.order_id VALUES (?, ?, ?, ?, ?)',
            (customer_id, address_id, datetime.now(), payment_method, 'Ожидание'),
        )
        order_id = cursor.fetchone()[0]

        total_amount = 0
        for str_book_id, item in cart.items():
            book_id = int(str_book_id)
            qty = item['qty']
            price = item['price']

            cursor.execute('SELECT stock FROM books WHERE book_id = ?', (book_id,))
            current_stock = cursor.fetchone()[0]
            if current_stock < qty:
                raise ValueError(
                    f"Книги «{item['title']}» недостаточно на складе (осталось {current_stock} шт.)"
                )

            cursor.execute(
                'INSERT INTO order_items (order_id, book_id, quantity, unit_price) VALUES (?, ?, ?, ?)',
                (order_id, book_id, qty, price),
            )
            cursor.execute(
                'UPDATE books SET stock = stock - ? WHERE book_id = ?',
                (qty, book_id),
            )
            total_amount += price * qty

        cursor.execute(
            'INSERT INTO payments (order_id, method, amount, paid_at) VALUES (?, ?, ?, ?)',
            (order_id, payment_method, total_amount, datetime.now()),
        )

        conn.commit()
        session['cart'] = {}
        session['cart_total'] = 0
        flash(f'Заказ №{order_id} успешно оформлен!', 'success')
        return redirect(url_for('catalog'))

    except Exception as e:
        if conn:
            conn.rollback()
        flash(f'Ошибка при оформлении заказа: {e}', 'danger')
        return redirect(url_for('view_cart'))
    finally:
        if conn:
            conn.close()


# --- ПУНКТ 4: ФУНКЦИОНАЛ АДМИНИСТРАТОРА И МЕНЕДЖЕРА (ЗАКАЗЫ) ---
@app.route('/manage/orders')
def manage_orders():
    if session.get('role') not in ('admin', 'manager'):
        flash('Доступ запрещен: требуется роль Администратора или Менеджера!', 'danger')
        return redirect(url_for('catalog'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT o.order_id, o.order_date, c.last_name + ' ' + c.first_name AS customer_name,
               a.address_text, o.payment_method, o.status
        FROM orders o
        LEFT JOIN customers c ON o.customer_id = c.customer_id
        LEFT JOIN addresses a ON o.address_id = a.address_id
        ORDER BY o.order_id DESC
    """)
    orders = cursor.fetchall()
    conn.close()
    return render_template('admin_orders.html', orders=orders)


@app.route('/manage/orders/update/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if session.get('role') not in ('admin', 'manager'):
        flash('Доступ запрещен!', 'danger')
        return redirect(url_for('catalog'))

    new_status = request.form.get('status')
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE orders SET status = ? WHERE order_id = ?',
            (new_status, order_id),
        )
        conn.commit()
        conn.close()
        flash(f'Статус заказа №{order_id} изменен на «{new_status}».', 'success')
    except Exception as e:
        flash(f'Ошибка обновления заказа: {e}', 'danger')

    return redirect(url_for('manage_orders'))


# --- ПУНКТ 2 И 4: БЛОК-СХЕМА 3 (УПРАВЛЕНИЕ КНИГАМИ ДЛЯ АДМИНИСТРАТОРА) ---
@app.route('/admin/books')
def admin_books():
    if session.get('role') != 'admin':
        flash('Доступ запрещен: управление товарами доступно только Администратору!', 'danger')
        return redirect(url_for('catalog'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT book_id, title, author, price, stock FROM books ORDER BY book_id DESC'
    )
    books = cursor.fetchall()
    conn.close()
    return render_template('admin_books.html', books=books)


@app.route('/admin/books/add', methods=['POST'])
def add_book():
    if session.get('role') != 'admin':
        flash('Доступ запрещен!', 'danger')
        return redirect(url_for('catalog'))

    title = request.form.get('title', '').strip()
    author = request.form.get('author', '').strip()
    try:
        price = float(request.form.get('price', 0))
        stock = int(request.form.get('stock', 0))
        if not title or not author or price <= 0 or stock < 0:
            raise ValueError('Проверьте корректность всех полей (цена > 0, остаток >= 0)!')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO books (title, author, price, stock) VALUES (?, ?, ?, ?)',
            (title, author, price, stock),
        )
        conn.commit()
        conn.close()
        flash(f'Новая книга «{title}» успешно добавлена!', 'success')
    except Exception as e:
        flash(f'Ошибка добавления товара: {e}', 'danger')

    return redirect(url_for('admin_books'))


@app.route('/admin/update_book/<int:book_id>', methods=['POST'])
def update_book(book_id):
    if session.get('role') != 'admin':
        flash('Доступ запрещен!', 'danger')
        return redirect(url_for('catalog'))

    title = request.form.get('title', '').strip()
    author = request.form.get('author', '').strip()
    try:
        price = float(request.form.get('price', 0))
        stock = int(request.form.get('stock', 0))
        if not title or not author or price <= 0 or stock < 0:
            raise ValueError('Некорректная цена или количество')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE books SET title = ?, author = ?, price = ?, stock = ? WHERE book_id = ?',
            (title, author, price, stock, book_id),
        )
        conn.commit()
        conn.close()
        flash('Сообщение: Товар обновлен', 'success')
    except Exception as e:
        flash(f'Сообщение об ошибке: {e}', 'danger')

    return redirect(url_for('admin_books'))


if __name__ == '__main__':
    app.run(debug=True)
