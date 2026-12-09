import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn import preprocessing
import matplotlib.pyplot as plt

import json
import os
import logging
import requests
import time

from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai import errors

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

INPUT_FILE = DATA_DIR / "mock-submissions.json"
OUTPUT_FILE = DATA_DIR / f"output_{str(datetime.now()).replace(' ', '_')}.json"
LOG_FILE = DATA_DIR / "run.log"

GEMINI_KEY = os.getenv("GEMINI_KEY")
JEV_KEY = os.getenv("JEV_KEY")

GEMINI_MODEL = "gemini-3.8-flash"
GEMINI_BACKUP_MODEL = "gemini-3.5-flash-lite"
JEV_MODEL = "jev-latest"

JEV_URL = os.getenv(
    "JEV_URL",
    "https://api.typesafe.ai/v1/systemone"
)

# USD per million tokens. Configure these in .env.
RATES = {
    "gemini_input": os.getenv("GEMINI_INPUT_USD_PER_1M"),
    "gemini_output": os.getenv("GEMINI_OUTPUT_USD_PER_1M"),
    "jev_input": os.getenv("JEV_INPUT_USD_PER_1M"),
    "jev_output": os.getenv("JEV_OUTPUT_USD_PER_1M"),
}

GEMINI_SYSTEM_PROMPT = """
Generate categories based on trends found in given student submissions.
Given:
- A question
- Student responses to said question
- A sample answer
- Additional instructor context

Requirements:
- There is no specified number of categories needed to be generated. 
- All generated categories should be based on trends found in student submissions. 
- Trends should identify partial understanding, common mistakes, and valid alternative solutions
- The output should be JSON with a list of the generated categories.

For all intents and purposes, categories represent trends.
"""

GEMINI_RESP_SCHEMA = {
    "type": "Object",
    "properties": {
        "categories": {
            "type": "LIST",
            "items": "STRING"
        }
    },
    "required": ["categories"]
}

def setup():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

    if not GEMINI_KEY or not JEV_KEY:
        raise RuntimeError("Missing GEMINI_KEY or JEV_KEY in .env")

def calculate_cost(input_tokens, output_tokens, input_rate, output_rate):
    if input_rate is None or output_rate is None:
        return None

    return (
        input_tokens * float(input_rate)
        + output_tokens * float(output_rate)
    ) / 1_000_000

def load_data():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError("Input JSON must contain a list.")

    return data

def get_usage(input_tokens, output_tokens, provider):
    input_tokens = input_tokens or 0
    output_tokens = output_tokens or 0

    cost = calculate_cost(
        input_tokens,
        output_tokens,
        RATES[f"{provider}_input"],
        RATES[f"{provider}_output"]
    )

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "estimated_cost_usd": cost
    }

# Category generation
def generate_categories(client: genai.Client, item):
    context = {
        "question": item["question"],
        "sample_answer": item.get("sample_ans", ""),
        "student_submissions": item.get(
            "student_submissions", []
        )
    }

    if item.get("instructor_context"):
        context["instructor_context"] = item["instructor_context"]

    prompt = (
        GEMINI_SYSTEM_PROMPT
        + "\n\nQUESTION DATA:\n"
        + json.dumps(context, ensure_ascii=False)
    )

    start_time_s = time.time()
    logging.info("Sent prompt to Gemini")
    response = None
    try: 
        response = client.models.generate_content( 
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=GEMINI_RESP_SCHEMA,
                temperature=0.2
            )
        )
    except errors.ServerError as serverErr:
        fail_time_s = time.time()
        logging.info("Gemini took %s seconds to fail.", (fail_time_s - start_time_s))
        logging.warning("Gemini died due to server error: %s. With status: %s", (serverErr.message), (serverErr.status))
        logging.info("Re-attempting with alternative Gemini model: %s", GEMINI_BACKUP_MODEL)

        response = client.models.generate_content( 
            model=GEMINI_BACKUP_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=GEMINI_RESP_SCHEMA,
                temperature=0.2
            )
        )

    end_time_s = time.time()
    logging.info("Gemini took %s seconds to successfully respond.", (end_time_s - start_time_s))

    rubric: dict = json.loads(response.text)

    categories: list = rubric.get("categories", [])

    if not len(categories) > 0:
        raise ValueError("No categories provided.")

    usage = response.usage_metadata
    token_usage = get_usage(getattr(usage, "prompt_token_count", 0), getattr(usage, "candidates_token_count", 0), "gemini")

    logging.info("Gemini generated %s categories. Tokens: %s", len(categories), token_usage["total_tokens"])

    return {
        "categories": categories,
        "usage": token_usage,
        "raw_response": response.text
    }


def score_categories(categories, submissions, question, sample_answer="", batch_size=1):
    aggregated = {
        category: {
            "category": category,
            "students_evaluated": 0,
            "students_exhibiting": 0,
            "probability_sum": 0.0,
            "student_results": []
        }
        for category in categories
    }

    for batch_start in range(0, len(submissions), batch_size):
        batch = submissions[batch_start:batch_start + batch_size]

        state = {
            "question": question,
            "sample_answer": sample_answer,
            "student_submissions": batch
        }

        questions = {}

        for category_index, category in enumerate(categories):
            for local_index, submission in enumerate(batch):
                global_index = batch_start + local_index
                question_id = f"category_{category_index}_student_{local_index}"

                questions[question_id] = {
                    "type": "noul",
                    "instructions": (
                        f"Evaluate student_submissions[{local_index}]. "
                        f"Does this response exhibit the following trend: "
                        f"'{category}'? "
                        "Consider the original question and sample answer. "
                        "Return yes only when there is evidence of this trend."
                    )
                }

        payload = {
            "model": JEV_MODEL,
            "state": state,
            "questions": questions
        }

        response = requests.post(
            JEV_URL,
            headers={
                "Authorization": f"Bearer {JEV_KEY}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=90
        )

        response.raise_for_status()
        data = response.json()
        answers = data.get("answers", {})

        for category_index, category in enumerate(categories):
            for local_index, submission in enumerate(batch):
                question_id = f"category_{category_index}_student_{local_index}"
                answer = answers.get(question_id, {})

                probability = answer.get("noul")

                if probability is None:
                    continue

                probability = float(probability)
                global_index = batch_start + local_index

                aggregated[category]["students_evaluated"] += 1
                aggregated[category]["probability_sum"] += probability

                is_present = probability >= 0.7

                if is_present:
                    aggregated[category]["students_exhibiting"] += 1

                aggregated[category]["student_results"].append({
                    "submission_index": global_index,
                    "probability": probability,
                    "present": is_present
                })

    results = []

    for category in categories:
        entry = aggregated[category]
        evaluated = entry["students_evaluated"]

        results.append({
            "category": category,
            "students_evaluated": evaluated,
            "students_exhibiting": entry["students_exhibiting"],
            "prevalence": (
                entry["students_exhibiting"] / evaluated
                if evaluated else None
            ),
            "average_probability": (
                entry["probability_sum"] / evaluated
                if evaluated else None
            ),
            "student_results": entry["student_results"]
        })

    return results
