from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from groq import Groq  # <-- Groq client library
from dotenv import load_dotenv
import os, json, sqlite3, hashlib, random, string
from datetime import datetime

load_dotenv()

# Groq client initialize ho raha hai aapki gsk_ wali key ke saath
client = Groq(api_key=os.getenv("XAI_API_KEY"))

app = Flask(__name__)
app.secret_key = 'linguaflow_secret_2026'
DB = 'users.db'

# ── Database System ───────────────────────────────────────────
def init_db():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')
    con.commit()
    con.close()

def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def generate_user_id():
    return 'LF-' + ''.join(random.choices(string.digits, k=6))

def get_user_by_email(email):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('SELECT * FROM users WHERE email=?', (email,))
    row = cur.fetchone()
    con.close()
    return row

def get_user_by_uid(uid):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('SELECT * FROM users WHERE user_id=?', (uid,))
    row = cur.fetchone()
    con.close()
    return row

def get_user_by_pk(pk):
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('SELECT * FROM users WHERE id=?', (pk,))
    row = cur.fetchone()
    con.close()
    return row

init_db()

LANGUAGES = [
    {"code": "af", "name": "Afrikaans"}, {"code": "sq", "name": "Albanian"},
    {"code": "ar", "name": "Arabic"}, {"code": "hy", "name": "Armenian"},
    {"code": "az", "name": "Azerbaijani"}, {"code": "eu", "name": "Basque"},
    {"code": "be", "name": "Belarusian"}, {"code": "bn", "name": "Bengali"},
    {"code": "bs", "name": "Bosnian"}, {"code": "bg", "name": "Bulgarian"},
    {"code": "ca", "name": "Catalan"}, {"code": "zh", "name": "Chinese (Simplified)"},
    {"code": "zh-TW", "name": "Chinese (Traditional)"}, {"code": "hr", "name": "Croatian"},
    {"code": "cs", "name": "Czech"}, {"code": "da", "name": "Danish"},
    {"code": "nl", "name": "Dutch"}, {"code": "en", "name": "English"},
    {"code": "et", "name": "Estonian"}, {"code": "fi", "name": "Finnish"},
    {"code": "fr", "name": "French"}, {"code": "gl", "name": "Galician"},
    {"code": "ka", "name": "Georgian"}, {"code": "de", "name": "German"},
    {"code": "el", "name": "Greek"}, {"code": "gu", "name": "Gujarati"},
    {"code": "ht", "name": "Haitian Creole"}, {"code": "ha", "name": "Hausa"},
    {"code": "he", "name": "Hebrew"}, {"code": "hi", "name": "Hindi"},
    {"code": "hu", "name": "Hungarian"}, {"code": "is", "name": "Icelandic"},
    {"code": "id", "name": "Indonesian"}, {"code": "ga", "name": "Irish"},
    {"code": "it", "name": "Italian"}, {"code": "ja", "name": "Japanese"},
    {"code": "jv", "name": "Javanese"}, {"code": "kn", "name": "Kannada"},
    {"code": "kk", "name": "Kazakh"}, {"code": "km", "name": "Khmer"},
    {"code": "ko", "name": "Korean"}, {"code": "ku", "name": "Kurdish"},
    {"code": "lo", "name": "Lao"}, {"code": "lv", "name": "Latvian"},
    {"code": "lt", "name": "Lithuanian"}, {"code": "mk", "name": "Macedonian"},
    {"code": "ms", "name": "Malay"}, {"code": "ml", "name": "Malayalam"},
    {"code": "mt", "name": "Maltese"}, {"code": "mi", "name": "Maori"},
    {"code": "mr", "name": "Marathi"}, {"code": "mn", "name": "Mongolian"},
    {"code": "ne", "name": "Nepali"}, {"code": "no", "name": "Norwegian"},
    {"code": "fa", "name": "Persian"}, {"code": "pl", "name": "Polish"},
    {"code": "pt", "name": "Portuguese"}, {"code": "pa", "name": "Punjabi"},
    {"code": "ro", "name": "Romanian"}, {"code": "ru", "name": "Russian"},
    {"code": "sr", "name": "Serbian"}, {"code": "sd", "name": "Sindhi"},
    {"code": "si", "name": "Sinhala"}, {"code": "sk", "name": "Slovak"},
    {"code": "sl", "name": "Slovenian"}, {"code": "so", "name": "Somali"},
    {"code": "es", "name": "Spanish"}, {"code": "sw", "name": "Swahili"},
    {"code": "sv", "name": "Swedish"}, {"code": "tl", "name": "Tagalog (Filipino)"},
    {"code": "ta", "name": "Tamil"}, {"code": "te", "name": "Telugu"},
    {"code": "th", "name": "Thai"}, {"code": "tr", "name": "Turkish"},
    {"code": "uk", "name": "Ukrainian"}, {"code": "ur", "name": "Urdu"},
    {"code": "uz", "name": "Uzbek"}, {"code": "vi", "name": "Vietnamese"},
    {"code": "cy", "name": "Welsh"}, {"code": "yi", "name": "Yiddish"},
    {"code": "yo", "name": "Yoruba"}, {"code": "zu", "name": "Zulu"}
]

# ── Auth Routes ───────────────────────────────────────────────
@app.route('/')
def splash():
    if 'user_pk' in session:
        return redirect(url_for('index'))
    return render_template('splash.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    data = request.get_json()
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '').strip()
    if not identifier or not password:
        return jsonify({'error': 'All fields required'}), 400
    user = get_user_by_email(identifier) or get_user_by_uid(identifier)
    if not user or user[4] != hash_password(password):
        return jsonify({'error': 'Invalid email/ID or password'}), 401
    session['user_pk'] = user[0]
    return jsonify({'success': True, 'name': user[2]})

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html')
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    if not name or not email or not password:
        return jsonify({'error': 'All fields required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    if get_user_by_email(email):
        return jsonify({'error': 'Email already registered'}), 409
    uid = generate_user_id()
    while get_user_by_uid(uid):
        uid = generate_user_id()
    try:
        con = sqlite3.connect(DB)
        cur = con.cursor()
        cur.execute(
            'INSERT INTO users (user_id, name, email, password, created_at) VALUES (?,?,?,?,?)',
            (uid, name, email, hash_password(password), datetime.now().strftime('%Y-%m-%d %H:%M'))
        )
        con.commit()
        pk = cur.lastrowid
        con.close()
        session['user_pk'] = pk
        return jsonify({'success': True, 'user_id': uid, 'name': name})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('splash'))

@app.route('/settings')
def settings():
    if 'user_pk' not in session:
        return redirect(url_for('login'))
    u = get_user_by_pk(session['user_pk'])
    return render_template('settings.html', user={
        'id': u[1], 'name': u[2], 'email': u[3], 'created': u[5]
    })

@app.route('/regenerate_id', methods=['POST'])
def regenerate_id():
    if 'user_pk' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    data = request.get_json()
    u = get_user_by_pk(session['user_pk'])
    if u[4] != hash_password(data.get('password', '')):
        return jsonify({'error': 'Incorrect password'}), 401
    new_uid = generate_user_id()
    while get_user_by_uid(new_uid):
        new_uid = generate_user_id()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('UPDATE users SET user_id=? WHERE id=?', (new_uid, session['user_pk']))
    con.commit()
    con.close()
    return jsonify({'success': True, 'new_id': new_uid})

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user_pk' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    data = request.get_json()
    u = get_user_by_pk(session['user_pk'])
    if u[4] != hash_password(data.get('password', '')):
        return jsonify({'error': 'Incorrect password'}), 401
    new_name = data.get('name', '').strip()
    if not new_name:
        return jsonify({'error': 'Name cannot be empty'}), 400
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('UPDATE users SET name=? WHERE id=?', (new_name, session['user_pk']))
    con.commit()
    con.close()
    return jsonify({'success': True})

# ── Main App & Groq Translation Logic ─────────────────────────────
@app.route('/app')
def index():
    if 'user_pk' not in session:
        return redirect(url_for('login'))
    u = get_user_by_pk(session['user_pk'])
    return render_template('index.html', languages=LANGUAGES,
                           user={'name': u[2], 'id': u[1]})

@app.route('/translate', methods=['POST'])
def translate():
    if 'user_pk' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    data = request.get_json()
    text = data.get('text', '').strip()
    src = data.get('src', 'auto')
    dest_code = data.get('dest', 'en')
    if not text:
        return jsonify({'error': 'No text provided'}), 400

    dest_name = next((l['name'] for l in LANGUAGES if l['code'] == dest_code), dest_code)
    src_name = next((l['name'] for l in LANGUAGES if l['code'] == src), None)

    if src == 'auto':
        prompt = f"""Translate the following text to {dest_name}.
Also detect the source language.
Respond ONLY with a valid JSON object. No markdown blocks, no extra text:
{{"translated": "translation here", "detected_lang": "detected language name"}}

Text to translate:
{text}"""
    else:
        prompt = f"""Translate the following text from {src_name} to {dest_name}.
Respond ONLY with a valid JSON object. No markdown blocks, no extra text:
{{"translated": "translation here", "detected_lang": "{src_name}"}}

Text to translate:
{text}"""

    try:
        # Groq key ke liye llama3 model best aur free hai
        response = client.chat.completions.create(
           model="llama-3.1-8b-instant", 
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2
        )
        raw = response.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
        return jsonify({
            "translated": result.get("translated", ""),
            "detected_lang": result.get("detected_lang", "")
        })
    except json.JSONDecodeError:
        return jsonify({"translated": raw, "detected_lang": ""})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)