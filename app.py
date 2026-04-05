from flask import Flask, render_template, request, redirect
import mysql.connector

app = Flask(__name__)

# MySQL connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="0507",
    database="timetable_db"
)

# 🧠 Convert hours → hr + min format
def format_time(hours):
    h = int(hours)
    m = int((hours - h) * 60)

    if h == 0:
        return f"{m} min"
    elif m == 0:
        return f"{h} hr"
    else:
        return f"{h} hr {m} min"

# 🏠 Home page
@app.route("/")
def home():
    cursor = db.cursor()
    cursor.execute("SELECT * FROM subjects")
    subjects = cursor.fetchall()

    msg = request.args.get("msg")  # ✅ message handler

    return render_template("dashboard.html", subjects=subjects, msg=msg)

# ➕ Add subject
@app.route("/add", methods=["POST"])
def add():
    name = request.form.get("name")
    difficulty = request.form.get("difficulty")
    level = request.form.get("level")

    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO subjects (subject_name, difficulty, level) VALUES (%s, %s, %s)",
        (name, difficulty, level)
    )
    db.commit()

    return redirect("/?msg=added")  # ✅ success message

# ⚡ Generate timetable
@app.route("/generate", methods=["POST"])
def generate():
    hours_input = request.form.get("hours")

    if not hours_input:
        return redirect("/?msg=error")  # optional error handling

    total_hours = int(hours_input)

    cursor = db.cursor()

    # Clear old timetable
    cursor.execute("DELETE FROM timetable")
    db.commit()

    cursor.execute("SELECT * FROM subjects")
    subjects = cursor.fetchall()

    total_weight = 0
    adjusted = []

    # Weight logic
    for s in subjects:
        diff = int(s[2])

        if s[3] == "weak":
            weight = diff + 3
        elif s[3] == "medium":
            weight = diff + 1
        else:
            weight = diff

        adjusted.append((s[1], diff, s[3], weight))
        total_weight += weight

    # SIMPLE VIEW
    simple_plan = []
    for item in adjusted:
        name, diff, level, weight = item
        raw_hours = (weight / total_weight) * total_hours
        formatted_time = format_time(raw_hours)

        simple_plan.append((name, diff, level, formatted_time))

    # WEEKLY VIEW
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekly_plan = []
    day_index = 0

    for item in adjusted:
        name, diff, level, weight = item
        raw_hours = (weight / total_weight) * total_hours
        formatted_time = format_time(raw_hours)

        day = days[day_index % 7]

        # Store numeric hours in DB
        cursor.execute(
            "INSERT INTO timetable (day, subject_name, hours) VALUES (%s, %s, %s)",
            (day, name, round(raw_hours, 2))
        )
        db.commit()

        weekly_plan.append((day, name, formatted_time))
        day_index += 1

    return render_template("timetable.html",
                           simple_plan=simple_plan,
                           weekly_plan=weekly_plan)

# 🗑 Delete full timetable
@app.route("/delete_timetable")
def delete_timetable():
    cursor = db.cursor()
    cursor.execute("DELETE FROM timetable")
    db.commit()
    return redirect("/view?msg=deleted")

# ❌ Delete subject
@app.route("/delete/<int:id>")
def delete(id):
    cursor = db.cursor()
    cursor.execute("DELETE FROM subjects WHERE id=%s", (id,))
    db.commit()
    return redirect("/?msg=deleted")

# 📊 View saved timetable
@app.route("/view")
def view_timetable():
    cursor = db.cursor()
    cursor.execute("SELECT day, subject_name, hours FROM timetable")
    data = cursor.fetchall()

    msg = request.args.get("msg")  # message for delete

    return render_template("view.html", data=data, msg=msg)

# ▶ Run app
if __name__ == "__main__":
    app.run(debug=True)