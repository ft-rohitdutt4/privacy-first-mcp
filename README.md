# Privacy-First MCP AI System

A multi-server MCP architecture that separates sensitive data processing
from LLM reasoning using deterministic routing.

## Architecture

- Local MCP Server → PII detection, redaction, secure computation
- Remote MCP Server → LLM reasoning (DeepSeek via OpenRouter)
- Streamlit Client → Privacy-aware request routing

## Features

- Sensitivity classification (LOW / MEDIUM / HIGH)
- Local redaction before remote LLM calls
- No raw confidential data leaves local boundary
- Hybrid local + cloud AI orchestration

## Run Locally

Start Local Server:
python local.py

Start Remote Server:
python remote.py

Start Client:
streamlit run app.py
