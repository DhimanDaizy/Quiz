from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import google.generativeai as genai

app = Flask(__name__)

# ✅ CONFIGURE GEMINI
genai.configure(api_key="AIzaSyAnC6Nfv2P84-AuKiSdPx9KIEIwzp9C-hE")
model = genai.GenerativeModel("models/gemini-2.0-flash")

# ✅ DATABASE INIT
def init_db():
    conn = sqlite3.connect('quiz.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        class_level TEXT,
        subject TEXT,
        score INTEGER
    )''')
    conn.commit()
    conn.close()

# ✅ QUESTION GENERATOR
def generate_questions(subject, grade_level):
    prompt = (
        f"Generate 10 multiple choice questions without any picture question for {subject.replace('_', ' ')} "
        f"for class {grade_level} students.Each questions must be different of the other Each question should have 4 options. "
        f"Also give the correct answer letter at the end of each question block.\n"
        f"Format:\nQ1. Question?\na) Option A\nb) Option B\nc) Option C\nd) Option D\nAnswer: b\n\n"
    )

    try:
        response = model.generate_content(prompt).text
        print("✅ Gemini Response:\n", response)
    except Exception as e:
        print("❌ Gemini Error:", e)
        return []

    # ✅ PARSE RESPONSE
    questions = []
    blocks = response.strip().split('\n\n')
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 6:
            question_text = lines[0].split(". ", 1)[-1].strip()
            options = [line.split(") ", 1)[-1].strip() for line in lines[1:5]]
            correct = lines[5].split(":")[-1].strip().lower()
            questions.append({
                "question": question_text,
                "options": options,
                "answer": correct
            })

    return questions

# ✅ ROUTES

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        return redirect(url_for('main', name=request.form['name'], age=request.form['age'], class_level=request.form['class_level']))
    return render_template('index.html')

@app.route('/main')
def main():
    return render_template('main.html', name=request.args['name'], age=request.args['age'], class_level=request.args['class_level'])

@app.route('/quiz/<subject>', methods=['POST'])
def quiz(subject):
    name = request.form['name']
    age = request.form['age']
    class_level = request.form['class']
    questions = generate_questions(subject, class_level)
    if not questions:
        return render_template('subject.html', name=name, age=age, class_level=class_level, subject=subject, questions=[], error="Sorry, questions could not be loaded.")
    return render_template('subject.html', name=name, age=age, class_level=class_level, subject=subject, questions=questions)

@app.route('/submit_quiz', methods=['POST'])
def submit_quiz():
    name = request.form['name']
    age = request.form['age']
    class_level = request.form['class_level']
    subject = request.form['subject']

    score = 0
    for i in range(10):
        correct = request.form.get(f'correct{i}')
        selected = request.form.get(f'q{i}')
        if selected == correct:
            score += 1

    conn = sqlite3.connect('quiz.db')
    c = conn.cursor()
    c.execute("INSERT INTO results (name, age, class_level, subject, score) VALUES (?, ?, ?, ?, ?)",
              (name, age, class_level, subject, score))
    conn.commit()

    c.execute("SELECT name, class_level, subject, score FROM results ORDER BY score DESC, id ASC LIMIT 5")
    top = [dict(name=row[0], class_level=row[1], subject=row[2], score=row[3]) for row in c.fetchall()]
    conn.close()

    return render_template('result.html', name=name, score=score, all_scores=top)

@app.route('/results')
def results():
    conn = sqlite3.connect('quiz.db')
    c = conn.cursor()
    c.execute("SELECT name, class_level, subject, score FROM results ORDER BY score DESC, id ASC LIMIT 20")
    top = [dict(name=row[0], class_level=row[1], subject=row[2], score=row[3]) for row in c.fetchall()]
    conn.close()
    return render_template('result.html', name="Guest", score=0, all_scores=top)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
