import sqlite3
import os
import random
from datetime import datetime

# =====================================================
# SAME PATH AS FLASK (CRITICAL FIX)
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

# =====================================================
# SAMPLE DATA
# =====================================================

titles = [
    "Atomic Habits", "Rich Dad Poor Dad", "Clean Code", "Harry Potter",
    "The Alchemist", "Deep Work", "1984", "Dune",
    "Sapiens", "Ikigai", "Zero to One", "Thinking Fast and Slow",
    "The Psychology of Money", "Start With Why", "Meditations"
]

authors = [
    "James Clear", "Robert Kiyosaki", "Robert Martin",
    "George Orwell", "Yuval Noah Harari",
    "Cal Newport", "Napoleon Hill"
]

categories = [
    "Self Development", "Business", "Programming",
    "Fiction", "Psychology", "History"
]

images = [
    "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f",
    "https://images.unsplash.com/photo-1519682337058-a94d519337bc",
    "https://images.unsplash.com/photo-1495446815901-a7297e633e8d"
]

# =====================================================
# MIGRATE FUNCTION
# =====================================================

def migrate():

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    # safety: ensure table exists (same as Flask)
    c.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        author TEXT,
        category TEXT,
        description TEXT,
        image TEXT,
        file TEXT,
        rating REAL DEFAULT 0,
        created_at TEXT
    )
    """)

    # OPTIONAL: clear old data (avoid duplicates)
    c.execute("DELETE FROM books")

    # insert 50 books
    for i in range(50):

        c.execute("""
        INSERT INTO books (
            title, author, category, description,
            image, file, rating, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            random.choice(titles) + f" #{i+1}",
            random.choice(authors),
            random.choice(categories),
            "A powerful book for learning and growth",
            random.choice(images),
            "",
            round(random.uniform(4.0, 5.0), 1),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

    conn.commit()
    conn.close()

    print("🔥 SUCCESS: 50 books added to Flask database!")

# =====================================================
# RUN
# =====================================================

if __name__ == "__main__":
    migrate()