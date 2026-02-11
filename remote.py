#!/usr/bin/env python3
"""
Remote Intelligence MCP Server (FastMCP)
Handles reasoning, summarization, classification, and public knowledge tasks.
Uses DeepSeek via OpenRouter.

STRICT RULE:
- No private data allowed.
- Input must be public or anonymized.
"""

import os
import re
from typing import List, Dict, Any
from fastmcp import FastMCP
import httpx
from dotenv import load_dotenv
load_dotenv()


# FastMCP initialization

mcp = FastMCP("remote-intelligence-server")

# OpenRouter Configuration
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "deepseek/deepseek-chat"

# Basic PII Guard (Remote must never accept raw PII)

SIMPLE_PII_CHECK = r"\b\d{3}-\d{2}-\d{4}\b|\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b|\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"


def contains_possible_pii(text: str) -> bool:
    return bool(re.search(SIMPLE_PII_CHECK, text))

# LLM Call Function
async def call_llm(prompt: str, max_tokens: int = 2000) -> Dict[str, Any]:

    if not OPENROUTER_API_KEY:
        return {"error": "OPENROUTER_API_KEY not set"}

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://privacy-mcp-system.local",
                },
                json={
                    "model": DEFAULT_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": 0.4
                },
                timeout=60.0
            )

            response.raise_for_status()
            result = response.json()

            return {
                "model": DEFAULT_MODEL,
                "usage": result.get("usage", {}),
                "output": result["choices"][0]["message"]["content"]
            }

        except Exception as e:
            return {"error": str(e)}

# Tools

@mcp.tool()
async def reason_about(query: str, context: str = "") -> Dict[str, Any]:
    """
    Logical reasoning about public topics.
    """

    combined = query + context
    if contains_possible_pii(combined):
        return {"error": "Potential PII detected. Rejecting request."}

    prompt = f"""
You are a logical reasoning assistant.

Question:
{query}

Context:
{context}

Provide structured, clear reasoning and a final answer.
"""

    result = await call_llm(prompt)

    return {
        "task": "reasoning",
        "query": query,
        "response": result
    }


@mcp.tool()
async def summarize_text(text: str, length: str = "moderate") -> Dict[str, Any]:
    """
    Summarize public or anonymized text.
    """

    if contains_possible_pii(text):
        return {"error": "Potential PII detected. Rejecting request."}

    instructions = {
        "brief": "in 2-3 sentences",
        "moderate": "in 1-2 paragraphs",
        "detailed": "comprehensively while preserving key details"
    }

    prompt = f"""
Summarize the following text {instructions.get(length, instructions['moderate'])}:

{text}
"""

    result = await call_llm(prompt)

    return {
        "task": "summarization",
        "length": length,
        "response": result
    }


@mcp.tool()
async def explain_concept(concept: str, audience: str = "intermediate") -> Dict[str, Any]:
    """
    Explain a public concept clearly.
    """

    prompt = f"""
Explain the concept '{concept}' for a {audience} audience.
Be accurate and structured.
"""

    result = await call_llm(prompt)

    return {
        "task": "explanation",
        "concept": concept,
        "audience": audience,
        "response": result
    }


@mcp.tool()
async def classify_text(text: str, categories: List[str]) -> Dict[str, Any]:
    """
    Classify public text into categories.
    """

    if contains_possible_pii(text):
        return {"error": "Potential PII detected. Rejecting request."}

    prompt = f"""
Classify the following text into one of these categories:
{", ".join(categories)}

Text:
{text}

Return category and reasoning.
"""

    result = await call_llm(prompt)

    return {
        "task": "classification",
        "categories": categories,
        "response": result
    }


@mcp.tool()
async def extract_insights(text: str, focus: str = "general") -> Dict[str, Any]:
    """
    Extract insights from public content.
    """

    if contains_possible_pii(text):
        return {"error": "Potential PII detected. Rejecting request."}

    prompt = f"""
Extract key insights from the text.
Focus area: {focus}

{text}

Return structured insights.
"""

    result = await call_llm(prompt, max_tokens=3000)

    return {
        "task": "insight_extraction",
        "focus": focus,
        "response": result
    }

# Run server

if __name__ == "__main__":
    mcp.run(transport="http", port=8002)

