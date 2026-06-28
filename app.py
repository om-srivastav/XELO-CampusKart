from flask import Flask, render_template, request, redirect, session
import sqlite3, os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'xelo_secret'

# UPLOAD FOLDER
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# DATABASE INIT
def init_db():
    conn = sqlite3.connect('xelo.db')
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT, password TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS items
                 (name TEXT, price INTEGER, contact TEXT, seller TEXT, college TEXT, city TEXT, image TEXT)''')

    conn.commit()
    conn.close()

init_db()

# OFFER
def calculate_offer(price):
    return int(price) - int(price)*10//100

# HOME
@app.route('/')
def home():
    return render_template('index.html')

# SIGNUP
@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        user = request.form.get('username')
        pwd = request.form.get('password')

        conn = sqlite3.connect('xelo.db')
        c = conn.cursor()
        c.execute("INSERT INTO users VALUES (?,?)", (user, pwd))
        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('signup.html')

# LOGIN
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = request.form.get('username')
        pwd = request.form.get('password')

        conn = sqlite3.connect('xelo.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (user, pwd))
        result = c.fetchone()
        conn.close()

        if result:
            session['user'] = user
            return redirect('/')
        else:
            return "<h3>Invalid Login</h3>"

    return render_template('login.html')

# ADD ITEM
@app.route('/add', methods=['GET','POST'])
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

        try:
            if file and file.filename != "":
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
        except Exception as e:
            print("ERROR SAVING FILE:", e)
            filename = ""

        conn = sqlite3.connect('xelo.db')
        c = conn.cursor()
        c.execute("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (name, price, contact, seller, college, city, filename))
        conn.commit()
        conn.close()

        return redirect('/view')

    return render_template('add.html')

# 🔥 VIEW ITEMS + SEARCH
@app.route('/view')
def view():
    search = request.args.get('search')

    conn = sqlite3.connect('xelo.db')
    c = conn.cursor()

    if search:
        c.execute("SELECT * FROM items WHERE name LIKE ?", ('%'+search+'%',))
    else:
        c.execute("SELECT * FROM items")

    data = c.fetchall()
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

    conn = sqlite3.connect('xelo.db')
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE seller=?", (session['user'],))
    data = c.fetchall()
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
    conn = sqlite3.connect('xelo.db')
    c = conn.cursor()
    c.execute("DELETE FROM items WHERE name=?", (name,))
    conn.commit()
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
