# LifeMate – AI Personal Life Assistant

## Project Overview

LifeMate is an AI-powered web application designed to help users manage their daily activities and personal well-being through a single platform. It combines an intelligent chatbot with productivity and personal tracking tools.

The application uses the Groq API to provide conversational assistance, emotional support, relationship guidance, and personalized suggestions.

## Features

- **AI Personal Assistant:** Provides conversational support, motivation, and everyday guidance.
- **Daily Planner:** Add, complete, and delete daily tasks.
- **Mood Tracker:** Record daily moods with personal notes.
- **Personal Journal:** Create, view, and delete journal entries.
- **Responsive Interface:** Simple and user-friendly design.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend Development |
| Flask | Web Framework |
| HTML5 | Website Structure |
| CSS3 | Styling and Design |
| JavaScript | Frontend Functionality |
| SQLite | Database Management |
| Groq API | AI Chatbot Integration |

## Project Structure

```text
LifeMate_AI/
│
├── app.py
├── lifemate.db
├── requirements.txt
├── README.md
└── .gitignore
```


## Database

LifeMate uses SQLite to store:

- Daily tasks
- Mood records
- Journal entries

The database is initialized automatically when the application starts.

## AI Integration

LifeMate integrates the Groq API using the Groq Python SDK to generate intelligent and context-aware chatbot responses.

**Default AI Model:** `llama-3.3-70b-versatile`

The model can be configured using the `GROQ_MODEL` environment variable.

## Future Enhancements

- User authentication and profile management.
- Voice-based AI assistance.
- Daily reminders and notifications.
- Mood analytics and reports.
- Cloud database integration.
- Improved chat history management.

## Project Objective

To develop an intelligent personal assistant that combines AI-powered conversational support with everyday productivity and personal tracking features in one application.

## Developer Information

**Project Name:** LifeMate – AI Personal Life Assistant

**Domain:** Artificial Intelligence and Web Development

**Department:** Computer Science and Engineering

---

**Security Note:** Never upload API keys or sensitive configuration files to GitHub.

**Disclaimer:** LifeMate provides general AI-based assistance and is not a replacement for professional medical or mental health care.
