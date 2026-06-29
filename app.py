from flask import Flask, render_template, request, redirect, session
import os
import psycopg2
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'xelo_secret'

# ==========================
# PostgreSQL Configuration
# ==========================

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://xelo_user:VIGl7g2DUoc24JceBepV9visfkJWAA5d@dpg-d911pieq1p3s738n1g00-a.oregon-postgres.render.com/xelo?sslmode=require"
)

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

# ==========================
# Upload Folder
# ==========================

UPLOAD_FOLDER = os.path.join(os.getcwd(), "static", "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ==========================
# Database Initialization
# ==========================

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            username VARCHAR(100) PRIMARY KEY,
            password VARCHAR(100)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS items(
            id SERIAL PRIMARY KEY,
            name VARCHAR(255),
            price INTEGER,
            contact VARCHAR(20),
            seller VARCHAR(100),
            college VARCHAR(255),
            city VARCHAR(255),
            image TEXT
        );
    """)

    conn.commit()
    cur.close()
    conn.close()

init_db()

# OFFER
def calculate_offer(price):
    return int(price) - int(price) * 10 // 100

# HOME
@app.route('/')
def home():
    return render_template('index.html')

# SIGNUP
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        user = request.form.get('username')
        pwd = request.form.get('password')

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (user, pwd)
        )

        conn.commit()
        cur.close()
        conn.close()

        return redirect('/login')

    return render_template('signup.html')

#Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form.get('username')
        pwd = request.form.get('password')

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (user, pwd)
        )

        result = cur.fetchone()

        cur.close()
        conn.close()

        if result:
            session['user'] = user
            return redirect('/')
        else:
            return "<h3>Invalid Login</h3>"

    return render_template('login.html')

# ADD ITEM
@app.route('/add', methods=['GET', 'POST'])
def add():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        contact = request.form.get('contact')
        college = request.form.get('college')
        city = request.form.get('city')
        seller = session['user']

        file = request.files.get('image')
        filename = ""

        if file and file.filename != "":
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO items
            (name, price, contact, seller, college, city, image)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """, (name, price, contact, seller, college, city, filename))

        conn.commit()
        cur.close()
        conn.close()

        return redirect('/view')

    return render_template('add.html')

# 🔥 VIEW ITEMS + SEARCH
@app.route('/view')
def view():
    search = request.args.get('search')

    conn = get_db_connection()
    cur = conn.cursor()

    if search:
        cur.execute(
            "SELECT name, price, contact, seller, college, city, image FROM items WHERE name ILIKE %s",
            ('%' + search + '%',)
        )
    else:
        cur.execute(
            "SELECT name, price, contact, seller, college, city, image FROM items"
        )

    data = cur.fetchall()

    cur.close()
    conn.close()

    items = []

    for row in data:
        items.append({
            'name': row[0],
            'price': row[1],
            'contact': row[2],
            'seller': row[3],
            'college': row[4],
            'city': row[5],
            'image': row[6],
            'offer': calculate_offer(row[1])
        })

    return render_template('view.html', items=items)

# 🧑 MY ITEMS (NEW)
@app.route('/myitems')
def myitems():
    if 'user' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT name, price, contact, seller, college, city, image
        FROM items
        WHERE seller=%s
    """, (session['user'],))

    data = cur.fetchall()

    cur.close()
    conn.close()

    items = []

    for row in data:
        items.append({
            'name': row[0],
            'price': row[1],
            'contact': row[2],
            'seller': row[3],
            'college': row[4],
            'city': row[5],
            'image': row[6]
        })

    return render_template('myitems.html', items=items)
# 🗑 DELETE ITEM (NEW)
@app.route('/delete/<name>')
def delete(name):

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM items WHERE name=%s",
        (name,)
    )

    conn.commit()

    cur.close()
    conn.close()

    return redirect('/myitems')
# 🎯 DEMO PAGE
@app.route('/demo')
def demo():
    return render_template('demo.html')
@app.route('/profile')
def profile():
    if 'user' not in session:
        return redirect('/login')
    return render_template('profile.html', user=session['user'])
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
