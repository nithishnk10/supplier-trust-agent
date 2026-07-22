# AI Supplier Trust Agent

An AI-powered supplier verification system that automatically gathers information from multiple online sources, extracts key business details using Large Language Models (LLMs), and generates a professional supplier verification report with a trust score.

---

## Overview

The AI Supplier Trust Agent helps verify the credibility of suppliers by:

- Searching multiple online sourcesgit status
- Scraping company websites
- Extracting business information using AI
- Calculating a trust score
- Generating a structured verification report

This project demonstrates how LLMs can be combined with web scraping and rule-based scoring to automate supplier due diligence.

---

## Features

- AI-powered supplier verification
- Multi-source company search
- Website and contact page scraping
- Business information extraction
- Email and phone extraction
- Social media detection
- Trust score calculation
- Professional supplier verification report
- Streamlit web interface

---

## Tech Stack

- Python
- Streamlit
- Groq LLM
- Apify Search API
- BeautifulSoup
- Requests
- Pydantic

---

## Project Structure

```
supplier-trust-agent/
│
├── agents/
├── chains/
├── models/
├── prompts/
├── scoring/
├── services/
├── tests/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── .env.example
└── .gitignore
```

---

## Workflow

```
User
   │
   ▼
Apify Search
   │
   ▼
Website Scraper
   │
   ▼
Evidence Builder
   │
   ▼
Groq LLM
   │
   ▼
Trust Engine
   │
   ▼
Supplier Verification Report
```

---

## Installation

Clone the repository:

```bash
git clone https://github.com/nithishnk10/supplier-trust-agent.git

cd supplier-trust-agent
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

### Windows

```bash
.venv\Scripts\activate
```

### Linux / macOS

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file using `.env.example`.

Example:

```env
GROQ_API_KEY=your_groq_api_key
APIFY_API_TOKEN=your_apify_api_token
```

---

## Run the Application

```bash
streamlit run app.py
```

Open your browser and visit:

```
http://localhost:8501
```

---

## Sample Output

The application generates a professional supplier verification report including:

- Executive Summary
- Trust Score
- AI Assessment
- Company Profile
- Contact Details
- Products & Services
- Certifications
- Industries Served
- Online Presence
- Business Strengths
- Missing Information
- Final Recommendation

---

## Future Improvements

- RAG-based knowledge retrieval
- Async web scraping
- FastAPI backend
- Database integration
- Redis caching
- Multi-agent workflow
- PDF report generation
- Additional supplier data sources

---

## License

This project is intended for educational and portfolio purposes.
