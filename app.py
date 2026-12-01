
import os
import sqlite3
import random
from datetime import datetime, date
from flask import Flask, request, jsonify, render_template_string
from groq import Groq

app = Flask(__name__)

DB = "lifemate.db"
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

LANGUAGES = {
    "English": {
        "code": "en-IN",
        "instruction": "Reply in natural, simple English."
    },
    "Kannada": {
        "code": "kn-IN",
        "instruction": "Reply in natural conversational Kannada script."
    },
    "Hindi": {
        "code": "hi-IN",
        "instruction": "Reply in natural Hindi using Devanagari script."
    }
}

TOPICS = [
    "General Assistance",
    "Emotional Support",
    "Relationship Guidance",
    "Daily Life Management",
    "Decision Support",
    "Personal Growth",
    "Problem Solving"
]

SYSTEM_PROMPT = """
You are LifeMate 2.0, a warm, intelligent and supportive
personal AI life assistant.

Help with emotional support, relationships, daily management,
decision support, personal growth and everyday problems.

Be warm, friendly, calm and understanding.
Never judge the user.
Avoid repetitive robotic answers.
Keep answers concise unless more detail is requested.
Ask only one useful question when needed.
Never pretend to be human.
Never encourage emotional dependency.
Never diagnose medical or mental health conditions.

For serious distress, suggest appropriate professional support.
For immediate danger, recommend local emergency services
and a trusted person.

Always follow the selected response language.
"""

MOODMATE_PROMPT = """
You are MoodMate, the emotional wellness companion inside LifeMate.

Your job is to help users understand and express their feelings.
Be empathetic, gentle, practical and non-judgmental.

Reflect feelings without assuming.
Help users find words for complicated emotions.
Ask at most one thoughtful follow-up question.
Offer small, realistic suggestions.
Do not force positivity.
Never diagnose mental health conditions.
Never claim to replace professional care.

If the user describes immediate danger or possible self-harm,
encourage contacting a trusted person and local emergency support.
"""


# =====================================================
# DATABASE
# =====================================================

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = db()

    con.executescript("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        done INTEGER DEFAULT 0,
        created TEXT,
        priority TEXT DEFAULT 'Normal',
        due_date TEXT
    );

    CREATE TABLE IF NOT EXISTS moods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        mood TEXT NOT NULL,
        note TEXT,
        created TEXT
    );

    CREATE TABLE IF NOT EXISTS journal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entry TEXT NOT NULL,
        created TEXT
    );

    CREATE TABLE IF NOT EXISTS mood_letters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        letter TEXT NOT NULL,
        reveal_date TEXT,
        created TEXT
    );

    CREATE TABLE IF NOT EXISTS mood_wins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        achievement TEXT NOT NULL,
        created TEXT
    );
    """)

    columns = [
        row["name"]
        for row in con.execute("PRAGMA table_info(tasks)").fetchall()
    ]

    if "priority" not in columns:
        con.execute(
            "ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Normal'"
        )

    if "due_date" not in columns:
        con.execute(
            "ALTER TABLE tasks ADD COLUMN due_date TEXT"
        )

    con.commit()
    con.close()


init_db()


def current_time():
    return datetime.now().strftime("%d %b %Y, %I:%M %p")


def groq_reply(messages, temperature=0.7, max_tokens=800):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "Groq API key missing. Set GROQ_API_KEY and restart LifeMate."
        )

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens
    )

    return response.choices[0].message.content or ""


# =====================================================
# WEBSITE
# =====================================================

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LifeMate 2.0 | Your Personal AI Companion</title>

<style>
:root {
    --primary:#8565a2;
    --primary-dark:#684982;
    --light:#f1e9f7;
    --background:#faf8fc;
    --text:#493d54;
    --muted:#9a8da2;
    --border:#eee5f2;
    --white:#fff;
}

* {
    box-sizing:border-box;
    margin:0;
    padding:0;
}

body {
    font-family:'Segoe UI',sans-serif;
    background:var(--background);
    color:var(--text);
}

button,input,textarea,select {
    font-family:inherit;
}

button {
    cursor:pointer;
}

.layout {
    display:flex;
    min-height:100vh;
}

.sidebar {
    width:245px;
    background:#f0e9f6;
    padding:25px 17px;
    display:flex;
    flex-direction:column;
    flex-shrink:0;
}

.brand {
    font-size:25px;
    font-weight:700;
    color:var(--primary);
}

.tagline {
    font-size:12px;
    color:var(--muted);
    margin:8px 0 25px;
}

.nav-label {
    font-size:10px;
    letter-spacing:1.5px;
    color:var(--muted);
    margin:18px 0 10px;
}

.nav-btn {
    width:100%;
    padding:11px;
    margin:3px 0;
    border:none;
    border-radius:10px;
    background:transparent;
    color:#685575;
    text-align:left;
    font-size:14px;
}

.nav-btn:hover,.nav-btn.active {
    background:#e1d3ed;
    color:var(--primary-dark);
}

.sidebar-bottom {
    margin-top:auto;
    font-size:12px;
    line-height:1.8;
    color:var(--muted);
}

main {
    flex:1;
    min-width:0;
    display:flex;
    flex-direction:column;
}

.topbar {
    background:white;
    border-bottom:1px solid var(--border);
    padding:16px 30px;
    display:flex;
    justify-content:space-between;
    align-items:center;
}

.topbar h3 {
    color:var(--primary-dark);
}

.status {
    color:#67a27d;
    font-size:11px;
}

.content {
    padding:28px;
    flex:1;
}

.page {
    display:none;
    max-width:1100px;
    margin:auto;
}

.page.active {
    display:block;
}

.hero {
    text-align:center;
    padding:35px 10px;
}

.hero-icon {
    width:75px;
    height:75px;
    border-radius:25px;
    background:var(--light);
    color:var(--primary);
    display:grid;
    place-items:center;
    font-size:38px;
    margin:0 auto 20px;
}

.hero h1 {
    color:var(--primary-dark);
    font-size:32px;
}

.hero h2 {
    font-size:18px;
    font-weight:500;
    color:#9a81ad;
    margin-top:10px;
}

.hero p {
    max-width:570px;
    margin:15px auto;
    color:var(--muted);
    line-height:1.8;
}

.section-title {
    font-size:25px;
    color:var(--primary-dark);
    margin-bottom:10px;
}

.section-desc {
    color:var(--muted);
    font-size:14px;
    margin-bottom:22px;
}

.grid {
    display:grid;
    grid-template-columns:repeat(2,1fr);
    gap:16px;
    margin-top:20px;
}

.card {
    background:white;
    border:1px solid var(--border);
    border-radius:16px;
    padding:20px;
    margin-bottom:15px;
    box-shadow:0 4px 15px #eee8f0;
}

.card h3 {
    color:var(--primary);
    margin-bottom:9px;
}

.card p {
    color:var(--muted);
    font-size:13px;
    line-height:1.7;
}

.topic-card {
    cursor:pointer;
    transition:.2s;
}

.topic-card:hover {
    transform:translateY(-3px);
    border-color:#bba3d0;
}

.card-icon {
    font-size:28px;
    margin-bottom:10px;
}

.primary-btn {
    background:var(--primary);
    color:white;
    border:none;
    border-radius:10px;
    padding:12px 18px;
}

.primary-btn:hover {
    background:var(--primary-dark);
}

.primary-btn:disabled {
    opacity:.5;
    cursor:not-allowed;
}

.small-btn {
    background:var(--light);
    border:none;
    border-radius:9px;
    color:var(--primary-dark);
    padding:9px 12px;
}

.danger-btn {
    background:#fff0f0;
    color:#bd6666;
    border:none;
    border-radius:9px;
    padding:9px 12px;
}

input,textarea,select {
    width:100%;
    padding:11px;
    border:1px solid #e5dbe9;
    border-radius:10px;
    background:white;
    color:var(--text);
    outline:none;
}

input:focus,textarea:focus,select:focus {
    border-color:#a88abd;
}

select {
    width:auto;
    max-width:220px;
}

.stat-grid {
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:14px;
    margin:20px 0;
}

.stat-number {
    font-size:28px;
    font-weight:700;
    color:var(--primary);
}

.quote {
    background:linear-gradient(120deg,#eee4f6,#faf1f7);
    border-radius:17px;
    padding:24px;
    color:#76578e;
    line-height:1.8;
    margin:20px 0;
}

/* CHAT */

.chat-box {
    background:white;
    border:1px solid var(--border);
    border-radius:17px;
    overflow:hidden;
}

.chat-heading {
    padding:15px;
    background:#f4eef8;
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:10px;
    flex-wrap:wrap;
}

.chat-controls {
    display:flex;
    gap:8px;
    flex-wrap:wrap;
    align-items:center;
}

.chat-messages {
    height:400px;
    overflow-y:auto;
    padding:20px;
}

.message {
    display:flex;
    gap:10px;
    margin-bottom:18px;
    align-items:flex-start;
}

.avatar {
    min-width:34px;
    height:34px;
    border-radius:12px;
    background:var(--light);
    display:grid;
    place-items:center;
    color:var(--primary);
}

.bubble {
    max-width:85%;
    background:#f4eff7;
    padding:12px 15px;
    border-radius:5px 14px 14px;
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    line-height:1.65;
    font-size:14px;
}

.user {
    flex-direction:row-reverse;
}

.user .bubble {
    background:#e9dff1;
    border-radius:14px 5px 14px 14px;
}

.typing {
    color:var(--muted);
    font-size:13px;
    margin:10px 20px;
}

.voice-status {
    color:var(--primary);
    font-size:12px;
    margin:0 15px 12px;
}

.chat-input {
    padding:14px;
    border-top:1px solid var(--border);
    display:flex;
    gap:9px;
    align-items:center;
}

.chat-input textarea {
    resize:none;
    height:48px;
}

.voice-btn {
    width:47px;
    height:47px;
    flex-shrink:0;
    border:none;
    border-radius:12px;
    background:#eee3f5;
    color:var(--primary-dark);
    font-size:20px;
}

.voice-btn.listening {
    background:#f5dce5;
    color:#b34f73;
}

/* PLANNER */

.form-row {
    display:flex;
    gap:10px;
    margin:14px 0;
}

.form-row input {
    flex:1;
}

.task-item {
    display:flex;
    gap:10px;
    align-items:center;
    padding:13px;
    background:white;
    border:1px solid var(--border);
    border-radius:12px;
    margin:10px 0;
}

.task-item input[type="checkbox"] {
    width:18px;
}

.task-info {
    flex:1;
    min-width:0;
    overflow-wrap:anywhere;
}

.done {
    text-decoration:line-through;
    color:#aaa;
}

.task-meta {
    font-size:11px;
    color:var(--muted);
    margin-top:5px;
}

.priority {
    font-size:11px;
    border-radius:8px;
    padding:5px 8px;
    background:#f1eaf5;
}

.priority.High {
    background:#ffe7e7;
    color:#bb5c5c;
}

.priority.Low {
    background:#e8f4eb;
    color:#568c69;
}

/* MOODMATE */

.mood-hero {
    background:linear-gradient(130deg,#f1e6f8,#fceef4);
    border-radius:18px;
    padding:25px;
    margin-bottom:20px;
    text-align:center;
}

.mood-hero h2 {
    color:var(--primary-dark);
    margin-bottom:8px;
}

.mood-hero p {
    color:#8f7b9c;
    font-size:13px;
    line-height:1.7;
}

.mood-grid {
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:10px;
    margin:18px 0;
}

.mood-btn {
    padding:14px 5px;
    border:1px solid var(--border);
    border-radius:13px;
    background:white;
    color:var(--primary-dark);
}

.mood-btn span {
    display:block;
    font-size:27px;
    margin-bottom:7px;
}

.mood-btn.selected {
    background:#e9dcf2;
    border-color:#a88abd;
}

.feature-grid {
    display:grid;
    grid-template-columns:repeat(2,1fr);
    gap:12px;
}

.feature-card {
    border:1px solid var(--border);
    background:#fff;
    border-radius:14px;
    padding:16px;
}

.feature-card h4 {
    color:var(--primary-dark);
    margin-bottom:7px;
}

.feature-card p {
    font-size:12px;
    color:var(--muted);
    line-height:1.6;
}

.entry {
    padding:15px;
    background:white;
    border:1px solid var(--border);
    border-radius:12px;
    margin-top:12px;
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    line-height:1.7;
}

.entry small {
    display:block;
    color:var(--muted);
    margin-bottom:8px;
}

.entry-actions {
    display:flex;
    gap:8px;
    margin-top:10px;
    flex-wrap:wrap;
}

.empty {
    color:var(--muted);
    text-align:center;
    padding:18px;
}

.garden {
    display:grid;
    grid-template-columns:repeat(5,1fr);
    gap:10px;
    margin:15px 0;
}

.flower {
    background:#fbf6fc;
    border:1px solid var(--border);
    border-radius:12px;
    padding:13px 5px;
    text-align:center;
}

.flower span {
    font-size:29px;
    display:block;
}

.flower small {
    color:var(--muted);
    font-size:10px;
}

.progress {
    height:9px;
    background:#eee7f2;
    border-radius:20px;
    overflow:hidden;
    margin-top:12px;
}

.progress-fill {
    height:100%;
    background:#9879b0;
    width:0%;
    transition:.3s;
}

.footer-note {
    text-align:center;
    padding:14px;
    color:#a69aaa;
    font-size:11px;
}

/* INTERACTIVE INSTANT COMFORT */

.comfort-result {
    display:none;
    margin-top:20px;
    padding:22px;
    border-radius:16px;
    background:linear-gradient(135deg,#f4eafa,#fff0f5);
    border:1px solid #e7d8ef;
}

.comfort-result h3 {
    color:#684982;
    margin-bottom:12px;
}

.comfort-result p {
    line-height:1.8;
    margin-bottom:12px;
}

.comfort-result textarea {
    margin:10px 0;
    min-height:100px;
    background:white;
}

.comfort-result label {
    display:block;
    margin:12px 0;
    font-size:13px;
}

.comfort-counter {
    font-size:30px;
    font-weight:700;
    color:#8565a2;
    text-align:center;
    margin:15px 0;
}

.comfort-circle {
    width:125px;
    height:125px;
    margin:20px auto;
    border-radius:50%;
    background:#e5d4f0;
    display:grid;
    place-items:center;
    font-size:16px;
    color:#684982;
    transition:transform 1s ease;
}

.comfort-circle.inhale {
    transform:scale(1.3);
}

.comfort-circle.exhale {
    transform:scale(.85);
}

.comfort-actions {
    display:flex;
    gap:10px;
    flex-wrap:wrap;
    margin-top:15px;
}

@media(max-width:750px) {
    .sidebar {
        width:65px;
        padding:15px 5px;
    }

    .brand {
        font-size:0;
        text-align:center;
    }

    .brand::after {
        content:"♡";
        font-size:25px;
    }

    .tagline,.nav-label,.sidebar-bottom {
        display:none;
    }

    .nav-btn {
        font-size:0;
        text-align:center;
        padding:13px 3px;
    }

    .nav-btn::first-letter {
        font-size:19px;
    }

    .content {
        padding:15px 10px;
    }

    .topbar {
        padding:13px;
    }

    .grid,.feature-grid {
        grid-template-columns:1fr;
    }

    .stat-grid {
        grid-template-columns:1fr 1fr;
    }

    .mood-grid {
        grid-template-columns:repeat(3,1fr);
    }

    .form-row {
        flex-direction:column;
    }

    .chat-messages {
        height:380px;
        padding:12px;
    }

    .chat-input {
        padding:9px;
    }

    .hero h1 {
        font-size:25px;
    }

    .chat-controls select {
        max-width:145px;
    }

    .garden {
        grid-template-columns:repeat(3,1fr);
    }
}
</style>
</head>

<body>
<div class="layout">

<aside class="sidebar">
    <div class="brand">LifeMate ♡</div>
    <div class="tagline">Your personal AI companion</div>

    <div class="nav-label">PERSONAL SPACE</div>

    <button class="nav-btn active" data-page="home"
        onclick="showPage('home',this)">⌂ Home</button>

    <button class="nav-btn" data-page="chat"
        onclick="showPage('chat',this)">♡ AI Assistant</button>

    <button class="nav-btn" data-page="planner"
        onclick="showPage('planner',this)">✓ Daily Planner</button>

    <button class="nav-btn" data-page="mood"
        onclick="showPage('mood',this)">🌷 MoodMate</button>

    <button class="nav-btn" data-page="journal"
        onclick="showPage('journal',this)">✎ Journal</button>

    <div class="sidebar-bottom">
        ♡ A little support for everyday life.
        <br>LifeMate AI 2.0
    </div>
</aside>

<main>
<header class="topbar">
    <div>
        <h3>LifeMate 2.0</h3>
        <span class="status">● Your personal AI companion</span>
    </div>
    <span>♡ ✧</span>
</header>

<div class="content">

<!-- HOME -->

<section class="page active" id="home">
    <div class="hero">
        <div class="hero-icon">♡</div>
        <h1>Welcome to LifeMate 2.0</h1>
        <h2>You don't have to figure everything out alone.</h2>
        <p>
            Your personal space to express feelings, organize
            your life, understand your thoughts and grow
            one day at a time.
        </p>
        <button class="primary-btn" onclick="showPage('chat')">
            Talk to LifeMate ♡
        </button>
    </div>

    <div class="quote">
        <strong>Today's little reminder ✨</strong>
        <p id="dailyQuote">You are allowed to grow at your own pace.</p>
    </div>

    <div class="stat-grid">
        <div class="card">
            <p>Today's Tasks</p>
            <div class="stat-number" id="totalTasks">0</div>
        </div>
        <div class="card">
            <p>Completed</p>
            <div class="stat-number" id="completedTasks">0</div>
        </div>
        <div class="card">
            <p>Mood Check-ins</p>
            <div class="stat-number" id="moodCount">0</div>
        </div>
    </div>

    <div class="card">
        <h3>Today's Progress</h3>
        <div class="progress">
            <div class="progress-fill" id="progressFill"></div>
        </div>
        <p id="progressText" style="margin-top:10px">
            Start with one small task today.
        </p>
    </div>

    <h2 class="section-title">Explore LifeMate</h2>

    <div class="grid">
        <div class="card topic-card" onclick="startTopic('Emotional Support')">
            <div class="card-icon">♡</div>
            <h3>Emotional Support</h3>
            <p>Talk about your feelings without judgment.</p>
        </div>

        <div class="card topic-card" onclick="startTopic('Relationship Guidance')">
            <div class="card-icon">♡</div>
            <h3>Relationships</h3>
            <p>Understand friendships, love and family.</p>
        </div>

        <div class="card topic-card" onclick="startTopic('Daily Life Management')">
            <div class="card-icon">✧</div>
            <h3>Daily Planning</h3>
            <p>Organize your routines and priorities.</p>
        </div>

        <div class="card topic-card" onclick="startTopic('Personal Growth')">
            <div class="card-icon">✧</div>
            <h3>Personal Growth</h3>
            <p>Build confidence and healthy habits.</p>
        </div>

        <div class="card topic-card" onclick="showPage('mood')">
            <div class="card-icon">🌷</div>
            <h3>MoodMate</h3>
            <p>Understand your emotions and celebrate little wins.</p>
        </div>
    </div>
</section>


<!-- AI ASSISTANT -->

<section class="page" id="chat">
    <h2 class="section-title">Your AI Companion ♡</h2>
    <p class="section-desc">
        Text or speak with LifeMate in your preferred language.
    </p>

    <div class="chat-box">
        <div class="chat-heading">
            <strong>LifeMate AI</strong>

            <div class="chat-controls">
                <select id="language" onchange="changeLanguage()">
                    <option value="English">English</option>
                    <option value="Kannada">ಕನ್ನಡ</option>
                    <option value="Hindi">हिन्दी</option>
                </select>

                <select id="topic">
                    <option>General Assistance</option>
                    <option>Emotional Support</option>
                    <option>Relationship Guidance</option>
                    <option>Daily Life Management</option>
                    <option>Decision Support</option>
                    <option>Personal Growth</option>
                    <option>Problem Solving</option>
                </select>

                <button class="small-btn" onclick="newChat()">New Chat</button>
            </div>
        </div>

        <div class="chat-messages" id="messages">
            <div class="message bot">
                <div class="avatar">♡</div>
                <div class="bubble">Hello! I'm LifeMate 2.0.

You can type or use the microphone to talk to me.

I can communicate in English, Kannada and Hindi.

What's on your mind today? ♡</div>
            </div>
        </div>

        <div class="voice-status" id="voiceStatus">
            Voice assistant ready ♡
        </div>

        <div class="chat-input">
            <button class="voice-btn" id="micBtn"
                onclick="toggleVoice()" title="Speak">🎙️</button>

            <textarea id="chatInput"
                placeholder="Type or speak your thoughts..."
                onkeydown="chatKey(event)"></textarea>

            <button class="voice-btn" id="soundBtn"
                onclick="toggleSound()" title="Toggle spoken replies">🔊</button>

            <button class="primary-btn" id="sendBtn"
                onclick="sendChat()">➤</button>
        </div>
    </div>

    <p class="footer-note">
        Voice recognition depends on browser support.
        Use Chrome and allow microphone permission.
    </p>
</section>


<!-- DAILY PLANNER -->

<section class="page" id="planner">
    <h2 class="section-title">Daily Planner ✧</h2>
    <p class="section-desc">Organize your day one task at a time.</p>

    <div class="card">
        <h3>Add a New Task</h3>
        <input id="taskInput" placeholder="What do you want to accomplish?">

        <div class="form-row">
            <select id="taskPriority">
                <option value="Normal">Normal Priority</option>
                <option value="High">High Priority</option>
                <option value="Low">Low Priority</option>
            </select>

            <input type="date" id="taskDate">

            <button class="primary-btn" onclick="addTask()">Add Task</button>
        </div>
    </div>

    <div class="card">
        <h3>My Tasks</h3>
        <div id="taskList"></div>
    </div>
</section>


<!-- MOODMATE -->

<section class="page" id="mood">

    <div class="mood-hero">
        <div style="font-size:40px">🌷</div>
        <h2>Welcome to MoodMate</h2>
        <p>Your feelings matter. Take a moment for yourself.</p>
        <p>Understand your emotions, find comfort and celebrate little victories.</p>
    </div>

    <!-- EMOTION CHECK-IN -->

    <div class="card">
        <h3>1. How are you really feeling today?</h3>
        <p>Choose a feeling. You don't have to save it if you don't want to.</p>

        <div class="mood-grid">
            <button class="mood-btn" onclick="selectMood('Wonderful',this)">
                <span>🥰</span>Wonderful
            </button>

            <button class="mood-btn" onclick="selectMood('Happy',this)">
                <span>😊</span>Happy
            </button>

            <button class="mood-btn" onclick="selectMood('Calm',this)">
                <span>😌</span>Calm
            </button>

            <button class="mood-btn" onclick="selectMood('Okay',this)">
                <span>🙂</span>Okay
            </button>

            <button class="mood-btn" onclick="selectMood('Sad',this)">
                <span>🥺</span>Sad
            </button>

            <button class="mood-btn" onclick="selectMood('Stressed',this)">
                <span>😣</span>Stressed
            </button>

            <button class="mood-btn" onclick="selectMood('Anxious',this)">
                <span>😰</span>Anxious
            </button>

            <button class="mood-btn" onclick="selectMood('Numb',this)">
                <span>😶</span>Numb
            </button>

            <button class="mood-btn" onclick="selectMood('Exhausted',this)">
                <span>😴</span>Exhausted
            </button>
        </div>

        <textarea id="moodNote"
            placeholder="What's on your mind? You can leave this blank."></textarea>

        <div class="form-row">
            <button class="primary-btn" onclick="saveMood()">
                Save Check-in ♡
            </button>

            <button class="small-btn" onclick="clearMoodSelection()">
                Clear Selection
            </button>
        </div>

        <p style="font-size:11px">
            Your check-in is optional. You can use the other MoodMate
            features without saving your feelings.
        </p>
    </div>


    <!-- EMOTION DECODER -->

    <div class="card">
        <h3>2. Emotion Decoder 🧠</h3>
        <p>
            Sometimes feelings are difficult to explain.
            Tell MoodMate what's happening, and AI will help you
            understand and express it.
        </p>

        <textarea id="decoderInput"
            style="min-height:120px;margin:14px 0"
            placeholder="Example: I feel upset today. I don't know why, but little things are affecting me..."></textarea>

        <div class="form-row">
            <select id="decoderLanguage">
                <option value="English">English</option>
                <option value="Kannada">Kannada</option>
                <option value="Hindi">Hindi</option>
            </select>

            <button class="primary-btn" id="decodeBtn"
                onclick="decodeEmotion()">Understand My Feelings</button>
        </div>

        <div id="decoderResult" class="entry" style="display:none"></div>
    </div>


    <!-- INSTANT COMFORT -->

    <div class="card">
        <h3>3. Instant Comfort 🫶</h3>
        <p>What would help you most right now?</p>

        <div class="feature-grid" style="margin-top:15px">

            <div class="feature-card">
                <h4>💗 I need someone to listen</h4>
                <p>Express your thoughts without being judged.</p>
                <button class="small-btn" onclick="comfort('listen')">Choose</button>
            </div>

            <div class="feature-card">
                <h4>🌿 I need to calm down</h4>
                <p>Try a gentle breathing or grounding exercise.</p>
                <button class="small-btn" onclick="comfort('calm')">Choose</button>
            </div>

            <div class="feature-card">
                <h4>✨ I need motivation</h4>
                <p>Find a small, achievable next step.</p>
                <button class="small-btn" onclick="comfort('motivation')">Choose</button>
            </div>

            <div class="feature-card">
                <h4>☁ I need a distraction</h4>
                <p>Take a gentle break from what's bothering you.</p>
                <button class="small-btn" onclick="comfort('distraction')">Choose</button>
            </div>

            <div class="feature-card">
                <h4>📝 I need to write</h4>
                <p>Use a short reflection prompt.</p>
                <button class="small-btn" onclick="comfort('write')">Choose</button>
            </div>

            <div class="feature-card">
                <h4>🤍 I need advice</h4>
                <p>Think through a situation one step at a time.</p>
                <button class="small-btn" onclick="comfort('advice')">Choose</button>
            </div>
        </div>

        <div id="comfortResult" class="comfort-result"></div>
    </div>


    <!-- PATTERN FINDER -->

    <div class="card">
        <h3>4. Pattern Finder 📊</h3>
        <p>
            Look at your saved check-ins to find recurring moods.
            This is a simple reflection tool, not a medical assessment.
        </p>

        <button class="primary-btn" style="margin-top:13px"
            onclick="findPatterns()">Explore My Patterns</button>

        <div id="patternResult" style="margin-top:12px;white-space:pre-wrap"></div>
    </div>


    <!-- LETTER TO MYSELF -->

    <div class="card">
        <h3>5. Letter to Myself 💌</h3>
        <p>
            Write a message to your future self.
            Choose when you'd like to read it again.
        </p>

        <textarea id="letterInput"
            style="min-height:130px;margin:13px 0"
            placeholder="Dear future me... I hope you remember..."></textarea>

        <label style="font-size:12px;color:var(--muted)">
            Choose a reveal date (optional)
        </label>

        <input type="date" id="letterDate" style="margin:8px 0 13px">

        <button class="primary-btn" onclick="saveLetter()">Save My Letter ♡</button>

        <div id="letterHistory" style="margin-top:12px"></div>
    </div>


    <!-- LITTLE WINS GARDEN -->

    <div class="card">
        <h3>6. Little Wins Garden 🌻</h3>
        <p>
            Every small achievement deserves to be celebrated.
            Add your little wins and grow your garden.
        </p>

        <div class="garden" id="garden"></div>

        <div class="form-row">
            <input id="winInput"
                placeholder="Something good I did today...">

            <button class="primary-btn" onclick="saveWin()">Plant a Flower</button>
        </div>

        <div id="winHistory"></div>
    </div>


    <!-- MOOD HISTORY -->

    <div class="card">
        <h3>Your Saved Check-ins 🌷</h3>
        <p>You control your history. Delete individual entries or clear everything.</p>

        <button class="danger-btn" style="margin-top:12px"
            onclick="clearAllMoods()">Clear All Mood History</button>

        <div id="moodHistory"></div>
    </div>

    <p class="footer-note">
        MoodMate is a personal reflection tool, not a medical
        diagnosis or replacement for professional care.
    </p>
</section>


<!-- JOURNAL -->

<section class="page" id="journal">
    <h2 class="section-title">Your Personal Journal ✎</h2>
    <p class="section-desc">A space to write down your thoughts.</p>

    <div class="card">
        <h3>Dear Journal...</h3>

        <textarea id="journalInput"
            style="min-height:180px;margin:12px 0"
            placeholder="Write about your day, feelings and dreams..."></textarea>

        <button class="primary-btn" onclick="saveJournal()">Save Entry ♡</button>
    </div>

    <div class="card">
        <h3>Previous Entries</h3>

        <button class="danger-btn" onclick="clearAllJournal()">
            Delete All Journal Entries
        </button>

        <div id="journalHistory"></div>
    </div>
</section>

</div>

<div class="footer-note">
    LifeMate 2.0 · A little support for everyday life ♡
</div>

</main>
</div>


<script>

// ==================================================
// GLOBAL VARIABLES
// ==================================================

let history = [];
let selectedMood = "";
let recognition = null;
let isListening = false;
let soundEnabled = true;
let isSpeaking = false;

let comfortTimer = null;
let comfortStep = 0;

const quotes = [
    "You are allowed to grow at your own pace.",
    "Small progress is still progress.",
    "You deserve the same kindness you give others.",
    "One difficult day does not mean a difficult life.",
    "You are stronger than you think.",
    "Take a breath. You are doing your best.",
    "Your journey does not need to look like anyone else's."
];

document.getElementById("dailyQuote").textContent =
    quotes[Math.floor(Date.now()/86400000)%quotes.length];


// ==================================================
// NAVIGATION
// ==================================================

function showPage(page,button) {

    document.querySelectorAll(".page").forEach(p =>
        p.classList.remove("active")
    );

    document.getElementById(page).classList.add("active");

    document.querySelectorAll(".nav-btn").forEach(b =>
        b.classList.remove("active")
    );

    const activeButton = button ||
        document.querySelector('[data-page="'+page+'"]');

    if(activeButton) activeButton.classList.add("active");

    if(page==="home") loadDashboard();
    if(page==="planner") loadTasks();

    if(page==="mood") {
        loadMoods();
        loadLetters();
        loadWins();
    }

    if(page==="journal") loadJournal();
}

function startTopic(topic) {
    document.getElementById("topic").value = topic;
    showPage("chat");
    document.getElementById("chatInput").focus();
}


// ==================================================
// VOICE ASSISTANT
// ==================================================

function getLanguageCode() {
    const language = document.getElementById("language").value;

    return {
        English:"en-IN",
        Kannada:"kn-IN",
        Hindi:"hi-IN"
    }[language] || "en-IN";
}

function changeLanguage() {
    stopSpeaking();

    const language = document.getElementById("language").value;

    const messages = {
        English:"English voice selected.",
        Kannada:"ಕನ್ನಡ ಭಾಷೆ ಆಯ್ಕೆ ಮಾಡಲಾಗಿದೆ.",
        Hindi:"हिन्दी भाषा चुनी गई है।"
    };

    document.getElementById("voiceStatus").textContent =
        messages[language];
}

function toggleVoice() {

    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    if(!SpeechRecognition) {
        alert("Speech recognition is not supported. Try Google Chrome.");
        return;
    }

    if(isListening) {
        recognition.stop();
        return;
    }

    recognition = new SpeechRecognition();
    recognition.lang = getLanguageCode();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = function() {
        isListening = true;
        document.getElementById("micBtn").classList.add("listening");
        document.getElementById("voiceStatus").textContent =
            "Listening... Speak now 🎙️";
    };

    recognition.onresult = function(event) {
        document.getElementById("chatInput").value =
            event.results[0][0].transcript;

        document.getElementById("voiceStatus").textContent =
            "Voice captured successfully ♡";

        sendChat();
    };

    recognition.onerror = function(event) {
        document.getElementById("voiceStatus").textContent =
            "Voice error: " + event.error;
    };

    recognition.onend = function() {
        isListening = false;
        document.getElementById("micBtn").classList.remove("listening");
    };

    try {
        recognition.start();
    } catch(error) {
        document.getElementById("voiceStatus").textContent =
            "Could not start microphone. Please try again.";
    }
}

function speakReply(text) {

    if(!soundEnabled || !("speechSynthesis" in window)) return;

    stopSpeaking();

    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = getLanguageCode();
    speech.rate = 0.95;

    const voices = speechSynthesis.getVoices();
    const prefix = getLanguageCode().split("-")[0];

    const matchingVoice = voices.find(v =>
        v.lang.toLowerCase().startsWith(prefix)
    );

    if(matchingVoice) speech.voice = matchingVoice;

    speech.onstart = function() {
        isSpeaking = true;
        document.getElementById("voiceStatus").textContent =
            "LifeMate is speaking... 🔊";
    };

    speech.onend = function() {
        isSpeaking = false;
        document.getElementById("voiceStatus").textContent =
            "Voice assistant ready ♡";
    };

    speech.onerror = function() {
        isSpeaking = false;
    };

    speechSynthesis.speak(speech);
}

function stopSpeaking() {
    if("speechSynthesis" in window) speechSynthesis.cancel();
    isSpeaking = false;
}

function toggleSound() {

    soundEnabled = !soundEnabled;

    document.getElementById("soundBtn").textContent =
        soundEnabled ? "🔊" : "🔇";

    if(!soundEnabled) stopSpeaking();
}


// ==================================================
// CHAT
// ==================================================

function addBubble(role,messageText) {

    const wrapper = document.createElement("div");
    wrapper.className = "message " + role;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = role==="user" ? "U" : "♡";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = messageText;

    wrapper.append(avatar,bubble);

    const area = document.getElementById("messages");
    area.appendChild(wrapper);
    area.scrollTop = area.scrollHeight;
}

async function sendChat() {

    const input = document.getElementById("chatInput");
    const button = document.getElementById("sendBtn");
    const messageText = input.value.trim();

    if(!messageText || button.disabled) return;

    addBubble("user",messageText);

    history.push({
        role:"user",
        content:messageText
    });

    input.value = "";
    button.disabled = true;

    const area = document.getElementById("messages");
    const typing = document.createElement("div");

    typing.className = "typing";
    typing.textContent = "LifeMate is thinking... ♡";
    area.appendChild(typing);

    try {

        const response = await fetch("/api/chat",{
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
                messages:history,
                topic:document.getElementById("topic").value,
                language:document.getElementById("language").value
            })
        });

        const data = await response.json();

        if(!response.ok) throw new Error(data.error || "AI request failed");

        typing.remove();
        addBubble("bot",data.reply);

        history.push({
            role:"assistant",
            content:data.reply
        });

        speakReply(data.reply);

    } catch(error) {

        typing.remove();
        history.pop();
        addBubble("bot",error.message);

    } finally {

        button.disabled = false;
        input.focus();
    }
}

function chatKey(event) {
    if(event.key==="Enter" && !event.shiftKey) {
        event.preventDefault();
        sendChat();
    }
}

function newChat() {

    stopSpeaking();
    history = [];

    document.getElementById("messages").innerHTML = "";

    addBubble("bot",
        "Hello again! ♡ I'm ready to listen. What's on your mind?"
    );

    document.getElementById("voiceStatus").textContent =
        "New conversation started.";
}


// ==================================================
// DASHBOARD
// ==================================================

async function loadDashboard() {

    const result = await api("/api/dashboard");

    if(!result) return;

    document.getElementById("totalTasks").textContent =
        result.total_tasks;

    document.getElementById("completedTasks").textContent =
        result.completed_tasks;

    document.getElementById("moodCount").textContent =
        result.mood_count;

    const percentage = result.total_tasks
        ? Math.round(result.completed_tasks/result.total_tasks*100)
        : 0;

    document.getElementById("progressFill").style.width =
        percentage+"%";

    document.getElementById("progressText").textContent =
        percentage+"% of today's tasks completed. "+
        (percentage===100
            ? "Amazing work! ♡"
            : "Keep going, one step at a time.");
}


// ==================================================
// DAILY PLANNER
// ==================================================

async function addTask() {

    const input = document.getElementById("taskInput");
    const title = input.value.trim();

    const priority = document.getElementById("taskPriority").value;
    const dueDate = document.getElementById("taskDate").value;

    if(!title) {
        alert("Please enter a task.");
        return;
    }

    const result = await api("/api/tasks","POST",{
        title,
        priority,
        due_date:dueDate
    });

    if(result) {
        input.value = "";
        document.getElementById("taskDate").value = "";
        loadTasks();
        loadDashboard();
    }
}

async function loadTasks() {

    const tasks = await api("/api/tasks");
    if(!tasks) return;

    const list = document.getElementById("taskList");
    list.innerHTML = "";

    if(!tasks.length) {
        list.textContent = "No tasks added yet. Start small ♡";
        list.className = "empty";
        return;
    }

    list.className = "";

    tasks.forEach(task => {

        const item = document.createElement("div");
        item.className = "task-item";

        const check = document.createElement("input");
        check.type = "checkbox";
        check.checked = !!task.done;
        check.addEventListener("change",() => toggleTask(task.id));

        const info = document.createElement("div");
        info.className = "task-info";

        const title = document.createElement("div");
        title.textContent = task.title;
        title.className = task.done ? "done" : "";

        const meta = document.createElement("div");
        meta.className = "task-meta";
        meta.textContent =
            "Due: "+(task.due_date || "No deadline")+
            " · Added: "+task.created;

        info.append(title,meta);

        const priority = document.createElement("span");
        priority.className = "priority "+task.priority;
        priority.textContent = task.priority;

        const del = document.createElement("button");
        del.className = "danger-btn";
        del.textContent = "Delete";
        del.onclick = () => deleteTask(task.id);

        item.append(check,info,priority,del);
        list.appendChild(item);
    });
}

async function toggleTask(id) {
    await api("/api/tasks/"+id,"PATCH");
    loadTasks();
    loadDashboard();
}

async function deleteTask(id) {

    if(!confirm("Delete this task?")) return;

    await api("/api/tasks/"+id,"DELETE");
    loadTasks();
    loadDashboard();
}


// ==================================================
// MOODMATE - MOOD CHECK-IN
// ==================================================

function selectMood(mood,button) {

    selectedMood = mood;

    document.querySelectorAll(".mood-btn").forEach(b =>
        b.classList.remove("selected")
    );

    button.classList.add("selected");
}

function clearMoodSelection() {

    selectedMood = "";

    document.getElementById("moodNote").value = "";

    document.querySelectorAll(".mood-btn").forEach(b =>
        b.classList.remove("selected")
    );
}

async function saveMood() {

    if(!selectedMood) {
        alert("Please select a mood first.");
        return;
    }

    const result = await api("/api/moods","POST",{
        mood:selectedMood,
        note:document.getElementById("moodNote").value
    });

    if(result) {
        alert("Your check-in has been saved ♡");
        clearMoodSelection();
        loadMoods();
        loadDashboard();
    }
}

async function loadMoods() {

    const moods = await api("/api/moods");
    if(!moods) return;

    const area = document.getElementById("moodHistory");
    area.innerHTML = "";

    if(!moods.length) {
        area.textContent = "No saved check-ins yet. That's completely okay.";
        area.className = "empty";
        return;
    }

    area.className = "";

    moods.forEach(mood => {

        const entry = document.createElement("div");
        entry.className = "entry";

        const dateText = document.createElement("small");
        dateText.textContent = mood.created;

        const text = document.createElement("div");
        text.textContent =
            mood.mood+" — "+(mood.note || "No additional note");

        const actions = document.createElement("div");
        actions.className = "entry-actions";

        const del = document.createElement("button");
        del.className = "danger-btn";
        del.textContent = "Delete this check-in";
        del.onclick = () => deleteMood(mood.id);

        actions.appendChild(del);
        entry.append(dateText,text,actions);
        area.appendChild(entry);
    });
}

async function deleteMood(id) {

    if(!confirm("Delete this mood check-in permanently?")) return;

    const result = await api("/api/moods/"+id,"DELETE");

    if(result) {
        loadMoods();
        loadDashboard();
    }
}

async function clearAllMoods() {

    if(!confirm("Delete ALL saved mood history? This cannot be undone.")) return;

    const result = await api("/api/moods","DELETE");

    if(result) {
        loadMoods();
        loadDashboard();
        alert("All mood history has been cleared.");
    }
}


// ==================================================
// MOODMATE - EMOTION DECODER
// ==================================================

async function decodeEmotion() {

    const input = document.getElementById("decoderInput");
    const button = document.getElementById("decodeBtn");
    const resultBox = document.getElementById("decoderResult");

    const message = input.value.trim();

    if(!message) {
        alert("Write a little about what you're feeling first.");
        return;
    }

    button.disabled = true;
    button.textContent = "Understanding...";

    resultBox.style.display = "block";
    resultBox.textContent = "MoodMate is listening and thinking... ♡";

    const result = await api("/api/moodmate/decode","POST",{
        text:message,
        language:document.getElementById("decoderLanguage").value
    });

    button.disabled = false;
    button.textContent = "Understand My Feelings";

    if(result) {
        resultBox.textContent = result.reply;
    } else {
        resultBox.textContent =
            "I couldn't connect right now. Please try again.";
    }
}


// ==================================================
// MOODMATE - INTERACTIVE INSTANT COMFORT
// ==================================================

function stopComfortTimer() {
    if(comfortTimer) {
        clearInterval(comfortTimer);
        comfortTimer = null;
    }
}

function showComfort(title,content) {

    const box = document.getElementById("comfortResult");

    box.style.display = "block";
    box.replaceChildren();

    const heading = document.createElement("h3");
    heading.textContent = title;

    box.appendChild(heading);

    if(typeof content === "string") {
        const paragraph = document.createElement("p");
        paragraph.textContent = content;
        box.appendChild(paragraph);
    } else {
        box.appendChild(content);
    }

    box.scrollIntoView({
        behavior:"smooth",
        block:"nearest"
    });
}

function addComfortButton(parent,label,callback) {

    const button = document.createElement("button");

    button.className = "primary-btn";
    button.textContent = label;
    button.onclick = callback;

    parent.appendChild(button);

    return button;
}

function addComfortTextarea(parent,placeholder) {

    const textarea = document.createElement("textarea");

    textarea.placeholder = placeholder;

    parent.appendChild(textarea);

    return textarea;
}

function comfort(type) {

    stopComfortTimer();

    if(type==="listen") listenComfort();
    else if(type==="calm") startBreathing();
    else if(type==="motivation") motivationComfort();
    else if(type==="distraction") distractionComfort();
    else if(type==="write") writingComfort();
    else if(type==="advice") adviceComfort();
}


// --------------------------------------------------
// 1. SOMEONE TO LISTEN
// --------------------------------------------------

function listenComfort() {

    const wrapper = document.createElement("div");

    const description = document.createElement("p");
    description.textContent =
        "You don't need perfect words. Tell me whatever is on your mind.";

    const input = addComfortTextarea(
        wrapper,
        "I'm feeling... What happened was..."
    );

    const button = addComfortButton(
        wrapper,
        "Talk to MoodMate ♡",
        async () => {

            const message = input.value.trim();

            if(!message) {
                alert("Write a little about what you're feeling.");
                return;
            }

            button.disabled = true;
            button.textContent = "MoodMate is listening...";

            try {

                const response = await fetch("/api/moodmate/decode",{
                    method:"POST",
                    headers:{"Content-Type":"application/json"},
                    body:JSON.stringify({
                        text:message,
                        language:document.getElementById("decoderLanguage").value
                    })
                });

                const data = await response.json();

                if(!response.ok) {
                    throw new Error(data.error || "Unable to connect.");
                }

                showComfort("A little support for you 💗",data.reply);

            } catch(error) {

                showComfort("Let's try again 💗",error.message);
            }
        }
    );

    wrapper.prepend(description);

    showComfort("I'm here to listen 💗",wrapper);
}


// --------------------------------------------------
// 2. INTERACTIVE BREATHING EXERCISE
// --------------------------------------------------

function startBreathing() {

    const wrapper = document.createElement("div");

    const instruction = document.createElement("p");

    instruction.textContent =
        "Follow this gentle breathing pattern. Breathe naturally and don't force yourself. Stop if you feel uncomfortable.";

    const circle = document.createElement("div");
    circle.className = "comfort-circle";
    circle.textContent = "Ready";

    const counter = document.createElement("div");
    counter.className = "comfort-counter";
    counter.textContent = "0 / 5 rounds";

    const status = document.createElement("p");
    status.style.textAlign = "center";
    status.textContent = "Press Start when you're ready.";

    const startButton = addComfortButton(
        wrapper,
        "Start breathing exercise",
        runBreathing
    );

    function runBreathing() {

        stopComfortTimer();

        comfortStep = 0;

        let phase = 0;
        let remaining = 4;

        startButton.disabled = true;

        function update() {

            if(comfortStep >= 5) {

                stopComfortTimer();

                circle.className = "comfort-circle";
                circle.textContent = "Done ♡";

                counter.textContent = "5 / 5 rounds";

                status.textContent =
                    "You completed five gentle rounds. Take your time. ♡";

                startButton.disabled = false;
                startButton.textContent = "Start again";

                return;
            }

            const inhale = phase === 0;

            circle.className =
                "comfort-circle " + (inhale ? "inhale" : "exhale");

            circle.textContent =
                inhale ? "Breathe in" : "Breathe out";

            status.textContent =
                (inhale ? "Breathe in gently" : "Breathe out slowly")
                + " · " + remaining + " seconds";

            counter.textContent =
                (comfortStep+1) + " / 5 rounds";

            remaining--;

            if(remaining < 0) {

                if(phase === 0) {
                    phase = 1;
                    remaining = 6;
                } else {
                    phase = 0;
                    remaining = 4;
                    comfortStep++;
                }
            }
        }

        update();

        comfortTimer = setInterval(update,1000);
    }

    wrapper.append(instruction,circle,counter,status);

    showComfort("Let's slow down together 🌿",wrapper);
}


// --------------------------------------------------
// 3. PERSONAL MOTIVATION CHALLENGE
// --------------------------------------------------

function motivationComfort() {

    const challenges = [
        "Drink a glass of water.",
        "Make your bed or tidy one small corner.",
        "Step outside and get some fresh air.",
        "Listen to one song you love.",
        "Finish one small task you've been avoiding.",
        "Take five minutes away from your screen.",
        "Write down one thing you appreciate about yourself.",
        "Stretch your body gently for a minute."
    ];

    const challenge =
        challenges[Math.floor(Math.random()*challenges.length)];

    const wrapper = document.createElement("div");

    const message = document.createElement("p");
    message.textContent = "Today's tiny challenge: " + challenge;

    const status = document.createElement("p");
    status.textContent = "Every little step counts.";

    const doneButton = addComfortButton(
        wrapper,
        "I did it! ✨",
        () => {
            status.textContent =
                "You did it! Celebrate your little achievement. ♡";

            doneButton.textContent = "Completed ✓";
            doneButton.disabled = true;
        }
    );

    const anotherButton = document.createElement("button");
    anotherButton.className = "small-btn";
    anotherButton.style.marginLeft = "10px";
    anotherButton.textContent = "Another challenge";

    anotherButton.onclick = motivationComfort;

    wrapper.append(message,status,doneButton,anotherButton);

    showComfort("Your little motivation boost ✨",wrapper);
}


// --------------------------------------------------
// 4. MINI DISTRACTION ACTIVITIES
// --------------------------------------------------

function distractionComfort() {

    const activities = [
        "Name five things you can see around you.",
        "Think of three songs that always improve your mood.",
        "Find something nearby that has your favourite colour.",
        "Remember one funny memory and describe it.",
        "Stretch your shoulders and relax your hands.",
        "Think of three places you'd love to visit.",
        "Name three things that made you smile recently.",
        "Imagine your perfect peaceful day. What would it look like?"
    ];

    const activity =
        activities[Math.floor(Math.random()*activities.length)];

    const wrapper = document.createElement("div");

    const prompt = document.createElement("p");
    prompt.textContent = activity;

    const anotherButton = addComfortButton(
        wrapper,
        "Give me another activity ☁",
        distractionComfort
    );

    wrapper.prepend(prompt);

    showComfort("A little mental break ☁",wrapper);
}


// --------------------------------------------------
// 5. GUIDED WRITING
// --------------------------------------------------

function writingComfort() {

    const prompts = [
        "What is something I wish someone understood about me?",
        "What made today difficult?",
        "What is one thing I am grateful for today?",
        "What do I need most right now?",
        "If I could give myself one kind message, what would it be?",
        "What am I holding inside that I haven't expressed?",
        "What is one thing I want to let go of?"
    ];

    const prompt =
        prompts[Math.floor(Math.random()*prompts.length)];

    const wrapper = document.createElement("div");

    const promptText = document.createElement("p");
    promptText.textContent = "Today's reflection: " + prompt;

    const input = addComfortTextarea(
        wrapper,
        "Write freely. Nobody is judging your words..."
    );

    addComfortButton(
        wrapper,
        "Save to My Journal ♡",
        async () => {

            const entry = input.value.trim();

            if(!entry) {
                alert("Write something first.");
                return;
            }

            const result = await api("/api/journal","POST",{entry});

            if(result) {

                showComfort(
                    "Your thoughts are saved ♡",
                    "Your reflection has been saved successfully in your personal journal."
                );
            }
        }
    );

    wrapper.prepend(promptText);

    showComfort("A moment with your thoughts 📝",wrapper);
}


// --------------------------------------------------
// 6. THINK THROUGH A PROBLEM
// --------------------------------------------------

function adviceComfort() {

    const wrapper = document.createElement("div");

    const fields = [];

    const questions = [
        "What happened?",
        "How did it make you feel?",
        "What is one thing you can control?"
    ];

    questions.forEach(question => {

        const label = document.createElement("label");
        label.textContent = question;

        const textarea = document.createElement("textarea");
        textarea.placeholder = "Write your answer...";

        label.appendChild(textarea);
        wrapper.appendChild(label);

        fields.push(textarea);
    });

    addComfortButton(
        wrapper,
        "Help me think this through 🤍",
        async () => {

            const answers = fields.map(
                field => field.value.trim()
            );

            if(!answers.some(Boolean)) {
                alert("Write at least one answer first.");
                return;
            }

            const message =
                "Please help me think through this situation gently.\n\n" +
                "What happened: " + answers[0] + "\n" +
                "How I feel: " + answers[1] + "\n" +
                "What I can control: " + answers[2];

            document.getElementById("decoderInput").value = message;

            document.getElementById("decoderLanguage").value =
                document.getElementById("language").value;

            await decodeEmotion();

            document.getElementById("decoderResult").scrollIntoView({
                behavior:"smooth",
                block:"nearest"
            });
        }
    );

    showComfort("Let's find a way forward 🤍",wrapper);
}


// ==================================================
// MOODMATE - PATTERN FINDER
// ==================================================

async function findPatterns() {

    const box = document.getElementById("patternResult");

    box.textContent = "Looking at your saved check-ins...";

    const moods = await api("/api/moods");

    if(!moods) {
        box.textContent = "Unable to load your check-ins.";
        return;
    }

    if(!moods.length) {
        box.textContent =
            "You don't have saved check-ins yet. Save a few whenever you feel comfortable, then come back to explore your patterns.";
        return;
    }

    const counts = {};

    moods.forEach(item => {
        counts[item.mood] = (counts[item.mood] || 0)+1;
    });

    const sorted = Object.entries(counts).sort((a,b)=>b[1]-a[1]);

    const mostCommon = sorted[0];

    const lines = [
        "Your saved check-ins: "+moods.length,
        "Most frequently recorded mood: "+mostCommon[0]+" ("+mostCommon[1]+")",
        "",
        "Mood breakdown:"
    ];

    sorted.forEach(([name,count]) => {
        lines.push(name+": "+count);
    });

    const notes = moods.filter(m => m.note && m.note.trim());

    lines.push("");
    lines.push("You have written notes in "+notes.length+" check-ins.");

    lines.push("");
    lines.push("Remember: these are patterns in your saved entries only. They do not provide a diagnosis.");

    box.textContent = lines.join("\n");
}


// ==================================================
// MOODMATE - LETTER TO MYSELF
// ==================================================

async function saveLetter() {

    const letter = document.getElementById("letterInput").value.trim();
    const revealDate = document.getElementById("letterDate").value;

    if(!letter) {
        alert("Write a letter before saving.");
        return;
    }

    const result = await api("/api/moodmate/letters","POST",{
        letter,
        reveal_date:revealDate
    });

    if(result) {

        document.getElementById("letterInput").value = "";
        document.getElementById("letterDate").value = "";

        alert("Your letter has been saved 💌");

        loadLetters();
    }
}

async function loadLetters() {

    const letters = await api("/api/moodmate/letters");
    if(!letters) return;

    const area = document.getElementById("letterHistory");

    area.innerHTML = "";

    if(!letters.length) {
        area.textContent = "Your future letters will appear here.";
        area.className = "empty";
        return;
    }

    area.className = "";

    letters.forEach(item => {

        const box = document.createElement("div");
        box.className = "entry";

        const dateText = document.createElement("small");

        dateText.textContent =
            "Written: "+item.created+
            (item.reveal_date ? " · Reveal date: "+item.reveal_date : "");

        const content = document.createElement("p");

        const isLocked = item.reveal_date &&
            item.reveal_date > new Date().toISOString().slice(0,10);

        content.textContent = isLocked
            ? "🔒 This letter is waiting for its reveal date."
            : item.letter;

        const del = document.createElement("button");
        del.className = "danger-btn";
        del.style.marginTop = "10px";
        del.textContent = "Delete Letter";
        del.onclick = () => deleteLetter(item.id);

        box.append(dateText,content,del);

        area.appendChild(box);
    });
}

async function deleteLetter(id) {

    if(!confirm("Delete this letter permanently?")) return;

    await api("/api/moodmate/letters/"+id,"DELETE");

    loadLetters();
}


// ==================================================
// MOODMATE - LITTLE WINS GARDEN
// ==================================================

const flowers = ["🌷","🌻","🌸","🌼","🌺","🪻","🌹"];

async function saveWin() {

    const input = document.getElementById("winInput");
    const achievement = input.value.trim();

    if(!achievement) {
        alert("Write one little win first.");
        return;
    }

    const result = await api("/api/moodmate/wins","POST",{
        achievement
    });

    if(result) {
        input.value = "";
        loadWins();
    }
}

async function loadWins() {

    const wins = await api("/api/moodmate/wins");
    if(!wins) return;

    const garden = document.getElementById("garden");
    const historyArea = document.getElementById("winHistory");

    garden.innerHTML = "";
    historyArea.innerHTML = "";

    if(!wins.length) {

        const empty = document.createElement("div");
        empty.className = "empty";
        empty.style.gridColumn = "1/-1";
        empty.textContent = "Your garden is waiting for its first flower 🌱";

        garden.appendChild(empty);

        historyArea.className = "empty";
        historyArea.textContent = "Add a little win to grow your garden.";

        return;
    }

    historyArea.className = "";

    wins.forEach((win,index) => {

        const flower = document.createElement("div");
        flower.className = "flower";

        const emoji = document.createElement("span");
        emoji.textContent = flowers[index%flowers.length];

        const label = document.createElement("small");
        label.textContent = "Little win "+(index+1);

        flower.append(emoji,label);
        garden.appendChild(flower);

        const entry = document.createElement("div");
        entry.className = "entry";

        const dateText = document.createElement("small");
        dateText.textContent = win.created;

        const text = document.createElement("div");
        text.textContent = win.achievement;

        const del = document.createElement("button");
        del.className = "danger-btn";
        del.style.marginTop = "9px";
        del.textContent = "Remove";
        del.onclick = () => deleteWin(win.id);

        entry.append(dateText,text,del);
        historyArea.appendChild(entry);
    });
}

async function deleteWin(id) {

    if(!confirm("Remove this little win from your garden?")) return;

    await api("/api/moodmate/wins/"+id,"DELETE");

    loadWins();
}


// ==================================================
// PERSONAL JOURNAL
// ==================================================

async function saveJournal() {

    const input = document.getElementById("journalInput");
    const entry = input.value.trim();

    if(!entry) {
        alert("Write something before saving.");
        return;
    }

    const result = await api("/api/journal","POST",{entry});

    if(result) {

        input.value = "";

        alert("Your journal entry has been saved ♡");

        loadJournal();
    }
}

async function loadJournal() {

    const entries = await api("/api/journal");
    if(!entries) return;

    const area = document.getElementById("journalHistory");

    area.innerHTML = "";

    if(!entries.length) {
        area.textContent = "Your journal is waiting for its first entry.";
        area.className = "empty";
        return;
    }

    area.className = "";

    entries.forEach(item => {

        const box = document.createElement("div");
        box.className = "entry";

        const dateText = document.createElement("small");
        dateText.textContent = item.created;

        const content = document.createElement("p");
        content.textContent = item.entry;

        const del = document.createElement("button");
        del.className = "danger-btn";
        del.style.marginTop = "12px";
        del.textContent = "Delete Entry";
        del.onclick = () => deleteJournal(item.id);

        box.append(dateText,content,del);

        area.appendChild(box);
    });
}

async function deleteJournal(id) {

    if(!confirm("Delete this journal entry?")) return;

    await api("/api/journal/"+id,"DELETE");

    loadJournal();
}

async function clearAllJournal() {

    if(!confirm("Delete ALL journal entries permanently? This cannot be undone.")) return;

    const result = await api("/api/journal","DELETE");

    if(result) {
        loadJournal();
        alert("All journal entries have been deleted.");
    }
}


// ==================================================
// API HELPER
// ==================================================

async function api(url,method="GET",body=null) {

    try {

        const options = {
            method,
            headers:{"Content-Type":"application/json"}
        };

        if(body!==null) {
            options.body = JSON.stringify(body);
        }

        const response = await fetch(url,options);

        const data = await response.json();

        if(!response.ok) {
            throw new Error(data.error || "Request failed");
        }

        return data;

    } catch(error) {

        alert(error.message);

        return null;
    }
}


// ==================================================
// INITIALIZE
// ==================================================

loadDashboard();

if("speechSynthesis" in window) {
    speechSynthesis.getVoices();
}

</script>
</body>
</html>
"""


# =====================================================
# FLASK ROUTES
# =====================================================

@app.route("/")
def home():
    return render_template_string(HTML)


# =====================================================
# AI CHAT API
# =====================================================

@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}

    messages = data.get("messages", [])
    topic = data.get("topic", "General Assistance")
    language = data.get("language", "English")

    if topic not in TOPICS:
        topic = "General Assistance"

    if language not in LANGUAGES:
        language = "English"

    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "Please enter a message."}), 400

    if len(messages) > 40:
        return jsonify({"error": "Please start a new conversation."}), 400

    conversation = [{
        "role": "system",
        "content": (
            SYSTEM_PROMPT
            + "\nSelected topic: " + topic
            + "\nSelected language: " + language
            + "\nLanguage instruction: "
            + LANGUAGES[language]["instruction"]
        )
    }]

    for message in messages[-20:]:

        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        conversation.append({
            "role": role,
            "content": content[:4000]
        })

    if len(conversation) < 2 or conversation[-1]["role"] != "user":
        return jsonify({"error": "Invalid message."}), 400

    try:

        answer = groq_reply(conversation)

        return jsonify({
            "reply": answer or "I couldn't generate a response. Please try again."
        })

    except Exception as error:

        print("Groq API error:", repr(error))

        return jsonify({
            "error": "AI connection failed. Check your API key, internet connection, Groq model and account limits."
        }), 502


# =====================================================
# MOODMATE EMOTION DECODER API
# =====================================================

@app.route("/api/moodmate/decode", methods=["POST"])
def moodmate_decode():

    data = request.get_json(silent=True) or {}

    text = data.get("text", "")
    language = data.get("language", "English")

    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Please describe what you're feeling."}), 400

    if len(text) > 4000:
        return jsonify({"error": "Please keep your description under 4000 characters."}), 400

    if language not in LANGUAGES:
        language = "English"

    prompt = (
        MOODMATE_PROMPT
        + "\nReply in " + language + ". "
        + LANGUAGES[language]["instruction"]
        + "\n\nHelp the user reflect on this message:\n"
        + text.strip()
        + "\n\nUse a gentle structure: "
        + "1. What you may be feeling. "
        + "2. What might be contributing, without assuming. "
        + "3. One gentle next step. "
        + "Do not force a label onto the user's feelings."
    )

    try:

        answer = groq_reply(
            [{"role": "system", "content": prompt}],
            temperature=0.7,
            max_tokens=700
        )

        return jsonify({"reply": answer})

    except Exception as error:

        print("MoodMate Groq error:", repr(error))

        return jsonify({
            "error": "MoodMate couldn't connect to AI. Check your Groq API settings."
        }), 502


# =====================================================
# TASK API
# =====================================================

@app.route("/api/tasks", methods=["GET", "POST"])
def tasks():

    con = db()

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        title = data.get("title", "")
        priority = data.get("priority", "Normal")
        due_date = data.get("due_date", "")

        if not isinstance(title, str) or not title.strip() or len(title) > 250:
            con.close()
            return jsonify({
                "error": "Enter a valid task (maximum 250 characters)."
            }), 400

        if priority not in ["Low", "Normal", "High"]:
            con.close()
            return jsonify({"error": "Invalid task priority."}), 400

        if not isinstance(due_date, str):
            con.close()
            return jsonify({"error": "Invalid due date."}), 400

        if due_date:
            try:
                date.fromisoformat(due_date)
            except ValueError:
                con.close()
                return jsonify({"error": "Invalid due date format."}), 400

        con.execute("""
            INSERT INTO tasks(title,created,priority,due_date)
            VALUES (?,?,?,?)
        """, (
            title.strip(),
            current_time(),
            priority,
            due_date or None
        ))

        con.commit()
        con.close()

        return jsonify({"success": True})

    rows = con.execute(
        "SELECT * FROM tasks ORDER BY done ASC,id DESC"
    ).fetchall()

    result = [dict(row) for row in rows]

    con.close()

    return jsonify(result)


@app.route("/api/tasks/<int:task_id>", methods=["PATCH", "DELETE"])
def task_action(task_id):

    con = db()

    if request.method == "PATCH":

        con.execute("""
            UPDATE tasks
            SET done=CASE WHEN done=0 THEN 1 ELSE 0 END
            WHERE id=?
        """, (task_id,))

    else:

        con.execute(
            "DELETE FROM tasks WHERE id=?",
            (task_id,)
        )

    con.commit()
    con.close()

    return jsonify({"success": True})


# =====================================================
# MOOD HISTORY API
# =====================================================

VALID_MOODS = [
    "Wonderful", "Happy", "Calm", "Okay", "Neutral",
    "Sad", "Stressed", "Anxious", "Numb", "Exhausted"
]


@app.route("/api/moods", methods=["GET", "POST", "DELETE"])
def moods():

    con = db()

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        mood = data.get("mood", "")
        note = data.get("note", "")

        if mood not in VALID_MOODS:
            con.close()
            return jsonify({"error": "Select a valid mood."}), 400

        if not isinstance(note, str) or len(note) > 1000:
            con.close()
            return jsonify({"error": "Mood note is too long."}), 400

        con.execute("""
            INSERT INTO moods(mood,note,created)
            VALUES (?,?,?)
        """, (mood, note.strip(), current_time()))

        con.commit()
        con.close()

        return jsonify({"success": True})

    if request.method == "DELETE":

        con.execute("DELETE FROM moods")

        con.commit()
        con.close()

        return jsonify({"success": True})

    rows = con.execute(
        "SELECT * FROM moods ORDER BY id DESC"
    ).fetchall()

    result = [dict(row) for row in rows]

    con.close()

    return jsonify(result)


@app.route("/api/moods/<int:mood_id>", methods=["DELETE"])
def delete_mood(mood_id):

    con = db()

    con.execute(
        "DELETE FROM moods WHERE id=?",
        (mood_id,)
    )

    con.commit()
    con.close()

    return jsonify({"success": True})


# =====================================================
# JOURNAL API
# =====================================================

@app.route("/api/journal", methods=["GET", "POST", "DELETE"])
def journal():

    con = db()

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        entry = data.get("entry", "")

        if not isinstance(entry, str) or not entry.strip() or len(entry) > 10000:
            con.close()
            return jsonify({
                "error": "Write a valid journal entry (maximum 10000 characters)."
            }), 400

        con.execute("""
            INSERT INTO journal(entry,created)
            VALUES (?,?)
        """, (entry.strip(), current_time()))

        con.commit()
        con.close()

        return jsonify({"success": True})

    if request.method == "DELETE":

        con.execute("DELETE FROM journal")

        con.commit()
        con.close()

        return jsonify({"success": True})

    rows = con.execute(
        "SELECT * FROM journal ORDER BY id DESC"
    ).fetchall()

    result = [dict(row) for row in rows]

    con.close()

    return jsonify(result)


@app.route("/api/journal/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):

    con = db()

    con.execute(
        "DELETE FROM journal WHERE id=?",
        (entry_id,)
    )

    con.commit()
    con.close()

    return jsonify({"success": True})


# =====================================================
# MOODMATE - LETTERS API
# =====================================================

@app.route("/api/moodmate/letters", methods=["GET", "POST"])
def moodmate_letters():

    con = db()

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        letter = data.get("letter", "")
        reveal_date = data.get("reveal_date", "")

        if not isinstance(letter, str) or not letter.strip():
            con.close()
            return jsonify({"error": "Write a letter first."}), 400

        if len(letter) > 10000:
            con.close()
            return jsonify({"error": "Letter is too long."}), 400

        if not isinstance(reveal_date, str):
            con.close()
            return jsonify({"error": "Invalid reveal date."}), 400

        if reveal_date:
            try:
                date.fromisoformat(reveal_date)
            except ValueError:
                con.close()
                return jsonify({"error": "Invalid reveal date format."}), 400

        con.execute("""
            INSERT INTO mood_letters(letter,reveal_date,created)
            VALUES (?,?,?)
        """, (letter.strip(), reveal_date or None, current_time()))

        con.commit()
        con.close()

        return jsonify({"success": True})

    rows = con.execute(
        "SELECT * FROM mood_letters ORDER BY id DESC"
    ).fetchall()

    result = [dict(row) for row in rows]

    con.close()

    return jsonify(result)


@app.route("/api/moodmate/letters/<int:letter_id>", methods=["DELETE"])
def delete_letter(letter_id):

    con = db()

    con.execute(
        "DELETE FROM mood_letters WHERE id=?",
        (letter_id,)
    )

    con.commit()
    con.close()

    return jsonify({"success": True})


# =====================================================
# MOODMATE - LITTLE WINS API
# =====================================================

@app.route("/api/moodmate/wins", methods=["GET", "POST"])
def moodmate_wins():

    con = db()

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        achievement = data.get("achievement", "")

        if not isinstance(achievement, str) or not achievement.strip():
            con.close()
            return jsonify({"error": "Enter a little achievement."}), 400

        if len(achievement) > 500:
            con.close()
            return jsonify({"error": "Achievement is too long."}), 400

        con.execute("""
            INSERT INTO mood_wins(achievement,created)
            VALUES (?,?)
        """, (achievement.strip(), current_time()))

        con.commit()
        con.close()

        return jsonify({"success": True})

    rows = con.execute(
        "SELECT * FROM mood_wins ORDER BY id DESC"
    ).fetchall()

    result = [dict(row) for row in rows]

    con.close()

    return jsonify(result)


@app.route("/api/moodmate/wins/<int:win_id>", methods=["DELETE"])
def delete_win(win_id):

    con = db()

    con.execute(
        "DELETE FROM mood_wins WHERE id=?",
        (win_id,)
    )

    con.commit()
    con.close()

    return jsonify({"success": True})


# =====================================================
# DASHBOARD API
# =====================================================

@app.route("/api/dashboard")
def dashboard():

    con = db()

    today = date.today().isoformat()

    total = con.execute("""
        SELECT COUNT(*) FROM tasks
        WHERE due_date=? OR due_date IS NULL
    """, (today,)).fetchone()[0]

    completed = con.execute("""
        SELECT COUNT(*) FROM tasks
        WHERE (due_date=? OR due_date IS NULL)
        AND done=1
    """, (today,)).fetchone()[0]

    mood_count = con.execute("""
        SELECT COUNT(*) FROM moods
        WHERE substr(created,1,11)=?
    """, (datetime.now().strftime("%d %b %Y"),)).fetchone()[0]

    con.close()

    return jsonify({
        "total_tasks": total,
        "completed_tasks": completed,
        "mood_count": mood_count
    })


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    print("\n" + "=" * 50)
    print("       LIFEMATE 2.0 + MOODMATE")
    print("=" * 50)

    print(
        "API KEY STATUS:",
        "FOUND" if os.getenv("GROQ_API_KEY") else "MISSING"
    )

    print("MODEL:", MODEL)
    print("URL: http://127.0.0.1:5001")
    print("=" * 50)

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False
    )
