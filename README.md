# AI Chatbot

A full-stack AI assistant that chats, answers questions about your uploaded files and uses tools.

## Features
- Email OTP verification and JWT login
- Streaming replies and saved chat history
- Questions on PDF, DOCX and image files (OCR + FAISS)
- Web search, stock price and calculator tools

## Tech Stack
React, Vite, FastAPI, PostgreSQL, SQLAlchemy, LangChain, LangGraph, Groq, FAISS

## Setup

### Backend
```bash
cd Backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Before running, create `Backend/.env`:
```
GROQ_API_KEY=
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/DBNAME
SECRET_KEY=
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
STOCK_API_KEY=
```

### Frontend
```bash
cd Frontend
npm install
npm run dev
```
Open http://localhost:5173
