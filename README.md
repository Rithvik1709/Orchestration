# JML Multi-Agent Pipeline

This demo shows an AI-powered Joiner/Mover/Leaver identity lifecycle pipeline using 3 chained LLM agents, built to showcase how AI can augment identity governance platforms like Aquera. It takes raw HR events, turns them into clean lifecycle decisions, and produces an ITSM-ready ticket so identity teams can see how automation and human review can work together.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
```

Add your `GROQ_API_KEY` to `.env` and get a free key at [console.groq.com](https://console.groq.com).

## Run CLI

```bash
python main.py
```

## Run UI

```bash
streamlit run app.py
```

## Three Agents

Parser Agent normalizes raw HR events into Joiner, Mover, or Leaver records and identifies missing fields. Access Decision Agent maps the parsed event to app provisioning and revocation actions based on department policy. Ticket Writer Agent turns the decision into a ServiceNow-style ticket with priorities, summaries, automated actions, and manual follow-ups.

## Tech Stack

Groq (free), Llama 3.3 70B, Streamlit, Python
