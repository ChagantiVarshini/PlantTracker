from flask import Flask, request, render_template, redirect, url_for
from datetime import datetime, timedelta

app = Flask(__name__)
users = {}  
plants = []  

@app.route('/')
def home():
    return render_template('index.html')

# ------------------ Registration ------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        uname = request.form['username']
        email = request.form['email']
        password = request.form['password']

        
        for u in users.values():
            if u['email'] == email:
                return render_template('register.html', error="Email already registered.")

        if uname in users:
            return render_template('register.html', error="Username already exists.")

        users[uname] = {'password': password, 'email': email}
        return redirect(url_for('login'))

    return render_template('register.html')

# ------------------ Login ------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        login_username = request.form['username']
        login_password = request.form['password']

        if login_username not in users:
            return render_template('login.html', error="User not found.")
        if users[login_username]['password'] != login_password:
            return render_template('login.html', error="Incorrect password.")

        return redirect(url_for('dashboard', username=login_username))

    return render_template('login.html')

# ------------------ Dashboard ------------------
@app.route('/dashboard/<username>')
def dashboard(username):
    return render_template('dashboard.html', username=username)

# ------------------ Add Plant ------------------
@app.route('/add_plant/<username>', methods=['GET', 'POST'])
def add_plant(username):
    if request.method == 'POST':
        name = request.form.get('name')
        watering = request.form.get('watering')
        fertilizing = request.form.get('fertilizing')
        last_care = request.form.get('last_care')
        notes = request.form.get('notes')  

        if not all([name, watering, fertilizing, last_care]):
            return "Missing data", 400

        try:
            plant = {
                'owner': username,
                'name': name,
                'watering_interval': int(watering),
                'fertilizing_interval': int(fertilizing),
                'last_care': datetime.strptime(last_care, "%Y-%m-%d"),
                'last_watering': datetime.strptime(last_care, "%Y-%m-%d"),
                'last_fertilizing': datetime.strptime(last_care, "%Y-%m-%d"),
                'notes': notes if notes else "—"  
            }
            plants.append(plant)
            return redirect(url_for('schedule', username=username))
        except ValueError:
            return "Invalid input", 400

    return render_template('add_plant.html', username=username)

# ------------------ Schedule ------------------
@app.route('/schedule/<username>')
def schedule(username):
    user_plants = [p for p in plants if p['owner'] == username]
    upcoming_schedule = []
    for plant in user_plants:
        last_date = plant['last_care']
        next_watering = last_date + timedelta(days=plant['watering_interval'])
        next_fertilizing = last_date + timedelta(days=plant['fertilizing_interval'])
        upcoming_schedule.append({
            'name': plant['name'],
            'next_watering': next_watering.strftime('%Y-%m-%d'),
            'next_fertilizing': next_fertilizing.strftime('%Y-%m-%d')
        })
    return render_template('schedule.html', username=username, schedule=upcoming_schedule)

# ------------------ View All Plants ------------------

@app.route('/viewall/<username>')
def viewall(username):
    user_plants = [p for p in plants if p['owner'] == username]
    for plant in user_plants:
        due_date = plant['last_care'] + timedelta(days=plant['watering_interval'])
        plant['is_dead'] = datetime.now().date() > due_date.date()

        if 'notes' not in plant:
            plant['notes'] = "—"
    return render_template('viewall.html', username=username, plants=user_plants)


# ------------------ Edit Plant ------------------
@app.route('/editinfo/<username>/<plant_name>', methods=['GET', 'POST'])
def editinfo(username, plant_name):
    plant = next((p for p in plants if p['owner'] == username and p['name'] == plant_name), None)
    if not plant:
        return "Plant not found"

    if request.method == 'POST':
        name = request.form.get('name')
        watering = request.form.get('watering')
        fertilizing = request.form.get('fertilizing')
        last_care = request.form.get('last_care')

        if not all([name, watering, fertilizing, last_care]):
            return "Missing data"

        try:
            
            if "history" not in plant:
                plant["history"] = []

            old_last_care = (
                plant['last_care'].strftime("%Y-%m-%d")
                if isinstance(plant['last_care'], datetime)
                else str(plant['last_care'])
            )

            plant['history'].append({
                "edited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "name": plant['name'],
                "watering_interval": plant['watering_interval'],
                "fertilizing_interval": plant['fertilizing_interval'],
                "last_care": old_last_care,
                "notes": request.form.get("notes") 
            })

            plant['name'] = name
            plant['watering_interval'] = int(watering)
            plant['fertilizing_interval'] = int(fertilizing)
            plant['last_care'] = datetime.strptime(last_care, "%Y-%m-%d")

            print("History updated:", plant['history']) 

            return redirect(url_for('viewall', username=username))

        except ValueError as e:
            print("Error:", e) 
            return "Invalid input"

    return render_template('editinfo.html', username=username, plant=plant)

# ------------------ Delete Plant (Manual) ------------------
@app.route('/delete/<username>/<plant_name>', methods=['POST'])
def delete_plant(username, plant_name):
    global plants
    plants = [p for p in plants if not (p['owner'] == username and p['name'] == plant_name)]
    return redirect(url_for('viewall', username=username))


# ------------------ Delete Dead Plant ------------------
@app.route('/delete_dead/<username>/<plant_name>', methods=['POST'])
def delete_dead_plant(username, plant_name):
    global plants
    plants = [p for p in plants if not (p['owner'] == username and p['name'] == plant_name)]
    return redirect(url_for('viewall', username=username))

# ------------------ statistics ------------------
@app.route('/statistics/<username>')
def statistics(username):
    user_plants = [p for p in plants if p['owner'] == username]
    stats = []
    now = datetime.now()

    for plant in user_plants:
        watering_due = plant['last_watering'] + timedelta(days=plant['watering_interval'])
        fertilizing_due = plant['last_fertilizing'] + timedelta(days=plant['fertilizing_interval'])

        stats.append({
            "name": plant['name'],
            "watering_on_time": 1 if now <= watering_due else 0,
            "watering_missed": 1 if now > watering_due else 0,
            "fertilizing_on_time": 1 if now <= fertilizing_due else 0,
            "fertilizing_missed": 1 if now > fertilizing_due else 0
        })


    if not stats:
        stats = [{"name": "No Plants", "watering_on_time": 0, "watering_missed": 0,
                  "fertilizing_on_time": 0, "fertilizing_missed": 0}]

    return render_template("statistics.html", username=username, stats=stats)
@app.route('/adminlogout')
def logout():
    return redirect(url_for('login'))
@app.route('/accountdelete/<username>')
def accountdelete(username):
    users.pop(username)
    return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(debug=True)