from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from dotenv import load_dotenv
import requests

# =========================================================
# LOAD ENV
# =========================================================
load_dotenv()

API_KEY = "sk-12a61d43c49c42a083617977aa7aed5b"
# =========================================================
# RITORIKA ONLINE LIBRARY
# =========================================================

app = Flask(__name__)

app.secret_key = "ritorika_super_secure_secret_key"

# =========================================================
# DATABASE
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

# =========================================================
# DIRECTORIES
# =========================================================

REQUIRED_DIRECTORIES = [
    "templates",
    "static",
    "static/uploads",
    "static/uploads/books",
    "static/uploads/audiobooks",
    "static/uploads/users",
    "static/assets",
    "static/assets/images",
    "static/assets/icons"
]

# =========================================================
# CREATE DIRECTORIES
# =========================================================

for directory in REQUIRED_DIRECTORIES:
    os.makedirs(directory, exist_ok=True)

# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# =========================================================
# CREATE TABLES
# =========================================================

def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    # USERS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fullname TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        profile_image TEXT DEFAULT '',
        created_at TEXT
    )
    """)

    # BOOKS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        category TEXT,
        description TEXT,
        image TEXT,
        file TEXT,
        rating REAL DEFAULT 0,
        created_at TEXT
    )
    """)

    # AUDIOBOOKS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audiobooks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        image TEXT,
        audio_file TEXT,
        created_at TEXT
    )
    """)

    # REVIEWS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER,
        comment TEXT,
        rating INTEGER,
        created_at TEXT
    )
    """)

    # FAVORITES
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER
    )
    """)

    # COMMUNITY POSTS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS community_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        created_at TEXT
    )
    """)

    # MARKETPLACE ORDERS
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_title TEXT,
        quantity INTEGER,
        address TEXT,
        status TEXT DEFAULT 'Pending',
        created_at TEXT
    )
    """)

    conn.commit()
    conn.close()

# =========================================================
# CREATE ADMIN
# =========================================================

def create_admin():
    conn = get_db_connection()
    cursor = conn.cursor()

    admin_email = "admin@ritorika.kz"

    existing_admin = cursor.execute(
        "SELECT * FROM users WHERE email = ?",
        (admin_email,)
    ).fetchone()

    if not existing_admin:
        hashed_password = generate_password_hash("admin123")

        cursor.execute("""
        INSERT INTO users (
            fullname,
            email,
            password,
            role,
            created_at
        )
        VALUES (?, ?, ?, ?, ?)
        """, (
            "Administrator",
            admin_email,
            hashed_password,
            "admin",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()

    conn.close()

# =========================================================
# INSERT DEMO BOOKS
# =========================================================

def insert_demo_books():
    conn = get_db_connection()
    cursor = conn.cursor()

    existing = cursor.execute("SELECT * FROM books").fetchone()

    if not existing:
        books = [
            (
                "Atomic Habits",
                "James Clear",
                "Self Development",
                "Build better habits every day.",
                "https://images.unsplash.com/photo-1512820790803-83ca734da794",
                "",
                4.9,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ),
            (
                "Rich Dad Poor Dad",
                "Robert Kiyosaki",
                "Finance",
                "Financial education book.",
                "https://images.unsplash.com/photo-1495446815901-a7297e633e8d",
                "",
                4.8,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        ]

        cursor.executemany("""
        INSERT INTO books (
            title,
            author,
            category,
            description,
            image,
            file,
            rating,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, books)

        conn.commit()

    conn.close()

# =========================================================
# INITIALIZATION
# =========================================================

create_tables()
create_admin()
insert_demo_books()

# =========================================================
# LANGUAGE SYSTEM
# =========================================================

@app.route('/change-language/<lang>')
def change_language(lang):
    session['lang'] = lang
    return redirect(request.referrer or url_for('landing'))

# =========================================================
# LANDING PAGE
# =========================================================

@app.route('/')
def landing():
    conn = get_db_connection()

    books = conn.execute("""
    SELECT * FROM books
    ORDER BY rating DESC
    LIMIT 6
    """).fetchall()

    conn.close()

    return render_template(
        'landing.html',
        books=books
    )

# =========================================================
# DASHBOARD
# =========================================================

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    books = conn.execute("""
    SELECT * FROM books
    ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        books=books
    )

# =========================================================
# REGISTER
# =========================================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()

        existing_user = cursor.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:
            flash("User already exists")
            return redirect(url_for('register'))

        cursor.execute("""
        INSERT INTO users (
            fullname,
            email,
            password,
            created_at
        )
        VALUES (?, ?, ?, ?)
        """, (
            fullname,
            email,
            hashed_password,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        flash("Registration successful")
        return redirect(url_for('login'))

    return render_template('register.html')

# =========================================================
# LOGIN
# =========================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['user_name'] = user['fullname']
            session['role'] = user['role']

            return redirect(url_for('dashboard'))

        flash("Invalid email or password")

    return render_template('login.html')

# =========================================================
# LOGOUT
# =========================================================

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))

# =========================================================
# BOOKS PAGE
# =========================================================

@app.route('/books')
def books():

    conn = get_db_connection()

    books = conn.execute("""
        SELECT * FROM books
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    print("BOOKS COUNT:", len(books))  # DEBUG

    return render_template("books.html", books=books)

# =========================================================
# BOOK DETAIL
# =========================================================

@app.route('/book/<int:book_id>')
def book_detail(book_id):

    conn = get_db_connection()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    reviews = conn.execute("""
    SELECT reviews.*, users.fullname
    FROM reviews
    JOIN users ON reviews.user_id = users.id
    WHERE book_id = ?
    ORDER BY reviews.id DESC
    """, (book_id,)).fetchall()

    conn.close()

    return render_template(
        'book_detail.html',
        book=book,
        reviews=reviews
    )

# =========================================================
# ADD REVIEW
# =========================================================

@app.route('/add-review/<int:book_id>', methods=['POST'])
def add_review(book_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    comment = request.form['comment']
    rating = request.form['rating']

    conn = get_db_connection()

    conn.execute("""
    INSERT INTO reviews (
        user_id,
        book_id,
        comment,
        rating,
        created_at
    )
    VALUES (?, ?, ?, ?, ?)
    """, (
        session['user_id'],
        book_id,
        comment,
        rating,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    return redirect(url_for('book_detail', book_id=book_id))

# =========================================================
# COMMUNITY
# =========================================================

@app.route('/community', methods=['GET', 'POST'])
def community():

    if request.method == 'POST':

        if 'user_id' not in session:
            return redirect(url_for('login'))

        content = request.form['content']

        conn = get_db_connection()

        conn.execute("""
        INSERT INTO community_posts (
            user_id,
            content,
            created_at
        )
        VALUES (?, ?, ?)
        """, (
            session['user_id'],
            content,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

    conn = get_db_connection()

    posts = conn.execute("""
    SELECT community_posts.*, users.fullname
    FROM community_posts
    JOIN users ON community_posts.user_id = users.id
    ORDER BY community_posts.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        'community.html',
        posts=posts
    )

# =========================================================
# AI CHAT
# =========================================================

@app.route('/ai-chat')
def ai_chat():
    return render_template('ai_chat.html')


@app.route('/ask-ai', methods=['POST'])
def ask_ai():

    user_message = request.json.get('message')

    try:
        response = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant for a book library app."},
                    {"role": "user", "content": user_message}
                ],
                "temperature": 0.7
            }
        )

        print("STATUS:", response.status_code)
        print("TEXT:", response.text)

        data = response.json()

        if "choices" not in data:
            return jsonify({"response": f"API ERROR: {data}"})

        ai_text = data["choices"][0]["message"]["content"]

        return jsonify({"response": ai_text})

    except Exception as e:
        return jsonify({"response": f"Exception: {str(e)}"})
# =========================================================
# MARKETPLACE
# =========================================================

@app.route('/marketplace')
def marketplace():

    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    conn.close()

    return render_template("marketplace.html", books=books)

# =========================================================
# ORDER BOOK
# =========================================================

@app.route('/order/<int:book_id>', methods=['POST'])
def order_book(book_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    address = request.form['address']

    conn = get_db_connection()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    conn.execute("""
    INSERT INTO orders (
        user_id,
        book_title,
        quantity,
        address,
        created_at
    )
    VALUES (?, ?, ?, ?, ?)
    """, (
        session['user_id'],
        book['title'],
        1,
        address,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    flash("Order placed successfully")

    return redirect(url_for('marketplace'))

# =========================================================
# PROFILE
# =========================================================

@app.route('/profile')
def profile():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session['user_id'],)
    ).fetchone()

    orders = conn.execute(
        "SELECT * FROM orders WHERE user_id = ?",
        (session['user_id'],)
    ).fetchall()

    conn.close()

    return render_template(
        'profile.html',
        user=user,
        orders=orders
    )

# =========================================================
# ADMIN PANEL
# =========================================================

@app.route('/admin')
def admin():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    users = conn.execute("""
    SELECT * FROM users
    ORDER BY id DESC
    """).fetchall()

    books = conn.execute("""
    SELECT * FROM books
    ORDER BY id DESC
    """).fetchall()

    orders = conn.execute("""
    SELECT * FROM orders
    ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        'admin.html',
        users=users,
        books=books,
        orders=orders
    )

# =========================================================
# ADD BOOK
# =========================================================

@app.route('/add-book', methods=['POST'])
def add_book():

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    title = request.form['title']
    author = request.form['author']
    category = request.form['category']
    description = request.form['description']
    image = request.form['image']

    conn = get_db_connection()

    conn.execute("""
    INSERT INTO books (
        title,
        author,
        category,
        description,
        image,
        created_at
    )
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        title,
        author,
        category,
        description,
        image,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    flash("Book added successfully")

    return redirect(url_for('admin'))

# =========================================================
# SEARCH
# =========================================================

@app.route('/search')
def search():

    query = request.args.get('query')

    conn = get_db_connection()

    books = conn.execute("""
    SELECT * FROM books
    WHERE title LIKE ?
    OR author LIKE ?
    OR category LIKE ?
    """, (
        f'%{query}%',
        f'%{query}%',
        f'%{query}%'
    )).fetchall()

    conn.close()

    return render_template(
        'search.html',
        books=books,
        query=query
    )

# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def page_not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(error):
    return render_template('500.html'), 500

@app.route('/admin')
def admin_panel():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    users = conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
    books = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()

    conn.close()

    return render_template(
        "admin.html",
        users=users,
        books=books,
        orders=orders
    )

@app.route('/admin/delete-user/<int:user_id>')
def delete_user(user_id):

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    conn.commit()
    conn.close()

    return redirect(url_for('admin_panel'))

@app.route('/admin/order-status/<int:order_id>/<status>')
def update_order(order_id, status):

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    conn.execute("""
        UPDATE orders
        SET status = ?
        WHERE id = ?
    """, (status, order_id))

    conn.commit()
    conn.close()

    return redirect(url_for('admin_panel'))
    
@app.route('/admin/add-book', methods=['POST'])
def admin_add_book():

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    title = request.form['title']
    author = request.form['author']
    category = request.form['category']
    description = request.form['description']
    image = request.form['image']

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO books (title, author, category, description, image, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        title,
        author,
        category,
        description,
        image,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    return redirect(url_for('admin_panel'))

@app.route('/admin/delete-book/<int:book_id>')
def delete_book(book_id):

    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    conn.execute("DELETE FROM books WHERE id = ?", (book_id,))

    conn.commit()
    conn.close()

    return redirect(url_for('admin_panel'))
    
# =========================================================
# RUN APP
# =========================================================

if __name__ == '__main__':
    app.run(debug=True)