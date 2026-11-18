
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

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

INPUT_FILE = DATA_DIR / "mock-submissions.json"
OUTPUT_FILE = DATA_DIR / "output.json"
LOG_FILE = DATA_DIR / "run.log"

GEMINI_KEY = os.getenv("GEMINI_KEY")
JEV_KEY = os.getenv("JEV_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
JEV_MODEL = os.getenv("JEV_MODEL", "jev-latest")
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

SYSTEM_PROMPT = """
Generate a fair grading rubric for a short-answer programming question.

Use the question, sample answer, student submissions, and optional
instructor context.

Requirements:
- Identify distinct grading categories.
- Use student submissions to identify partial understanding,
  common mistakes, and valid alternative solutions.
- Do not penalize harmless formatting differences.
- Do not create a category for every individual mistake.
- Each category must have five scoring levels, from 0 to 4.
- Level 0 means no credit; level 4 means full credit.
- Each level must describe observable characteristics of an answer.
- Categories should not overlap unnecessarily.
- Do not grade the students yourself.

Return JSON matching the requested schema.
"""

RUBRIC_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "categories": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "name": {"type": "STRING"},
                    "description": {"type": "STRING"},
                    "levels": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"}
                    }
                },
                "required": ["name", "description", "levels"]
            }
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
        raise RuntimeError(
            "Missing GEMINI_KEY or JEV_KEY in .env"
        )


def load_data():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError("Input JSON must contain a list.")

    return data


def save_output(output):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)


def calculate_cost(input_tokens, output_tokens, input_rate, output_rate):
    if input_rate is None or output_rate is None:
        return None

    return (
        input_tokens * float(input_rate)
        + output_tokens * float(output_rate)
    ) / 1_000_000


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

# Part 1 Gemini Rubric Generation
def generate_rubric(client, item):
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
        SYSTEM_PROMPT
        + "\n\nQUESTION DATA:\n"
        + json.dumps(context, ensure_ascii=False)
    )

    start_time_s = time.time()
    logging.info("Sent prompt to Gemini")
    response = client.models.generate_content( #! issue occurs in here
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=RUBRIC_SCHEMA,
            temperature=0.2
        )
    )
    end_time_s = time.time()
    logging.info("Gemini took %s seconds to respond.", (end_time_s - start_time_s))

    rubric = json.loads(response.text)

    categories = rubric.get("categories", [])

    if not 1 <= len(categories) <= 10:
        raise ValueError("Invalid number of rubric categories.")

    for category in categories:
        if len(category.get("levels", [])) != 5:
            raise ValueError(
                f"Invalid scoring levels: {category.get('name')}"
            )

    usage = response.usage_metadata
    token_usage = get_usage(getattr(usage, "prompt_token_count", 0), getattr(usage, "candidates_token_count", 0), "gemini")

    logging.info("Gemini generated %s categories. Tokens: %s", len(categories), token_usage["total_tokens"])

    return {
        "categories": categories,
        "usage": token_usage,
        "raw_response": response.text
    }


# part 2 Jev batch "grading" / scoring
def grade_submission(submission, question, sample_answer, categories):
    state = {
        "question": question,
        "sample_answer": sample_answer,
        "student_submission": submission
    }

    questions = {}

    for i, category in enumerate(categories):
        questions[f"category_{i}"] = {
            "type": "score",
            "instructions": (
                f"Evaluate only this category: {category['name']}. "
                f"{category['description']} "
                "Use the provided scoring levels."
            ),
            "criteria": category["levels"]
        }

    payload = {
        "model": JEV_MODEL,
        "state": state,
        "questions": questions
    }

    start_time_s = time.time()
    logging.info("Requested Jev...")
    response = requests.post(
        JEV_URL,
        headers={
            "Authorization": f"Bearer {JEV_KEY}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=90
    )

    end_time_s = time.time()
    logging.info("Jev took %s seconds to respond.", (end_time_s - start_time_s))

    response.raise_for_status(); data:dict = response.json()

    answers = data.get("answers", {})
    scores = []

    for i, category in enumerate(categories):
        answer = answers.get(f"category_{i}", {})

        scores.append({
            "category": category["name"],
            "score": answer.get("score"),
            "max_score": 4,
            "confidence": answer.get("confidence"),
            "probabilities": answer.get("probabilities"),
            "raw_answer": answer
        })

    usage:dict = data.get("usage", {})

    token_usage = get_usage(
        usage.get("input_tokens"),
        usage.get("output_tokens"),
        "jev"
    )

    return {
        "scores": scores,
        "usage": token_usage,
        "model": data.get("model", JEV_MODEL),
        "raw_response": data
    }

def process_question(client, item, question_index):
    logging.info("Processing question %s", question_index)

    rubric = generate_rubric(client, item)

    categories = rubric["categories"]
    submissions = item.get("student_submissions", [])

    results = []

    jev_usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "estimated_cost_usd": 0
    }

    jev_cost_known = True

    for index, submission in enumerate(submissions):

        logging.info(
            "Grading submission %s/%s",
            index + 1,
            len(submissions)
        )

        try:
            result = grade_submission(
                submission,
                item["question"],
                item.get("sample_ans", ""),
                categories
            )

            usage = result["usage"]

            for key in [
                "input_tokens",
                "output_tokens",
                "total_tokens"
            ]:
                jev_usage[key] += usage[key]

            if usage["estimated_cost_usd"] is None:
                jev_cost_known = False
            else:
                jev_usage["estimated_cost_usd"] += (
                    usage["estimated_cost_usd"]
                )

            results.append({
                "submission_index": index,
                "submission": submission,
                "status": "success",
                **result
            })

        except Exception as error:

            logging.exception(
                "Failed grading submission %s",
                index
            )

            results.append({
                "submission_index": index,
                "submission": submission,
                "status": "error",
                "error": str(error),
                "scores": []
            })

    if not jev_cost_known:
        jev_usage["estimated_cost_usd"] = None

    return {
        "question_index": question_index,
        "question": item["question"],
        "sample_answer": item.get("sample_ans", ""),
        "instructor_context": item.get("instructor_context"),
        "rubric": categories,
        "gemini": {
            "model": GEMINI_MODEL,
            "usage": rubric["usage"],
            "raw_response": rubric["raw_response"]
        },
        "jev_usage": jev_usage,
        "results": results
    }

def main():
    setup()
    items = load_data()
    client = genai.Client(api_key=GEMINI_KEY)
    output = {
        "run_started_utc": datetime.now(timezone.utc).isoformat(),
        "models": {
            "gemini": GEMINI_MODEL,
            "jev": JEV_MODEL
        },
        "questions": []
    }

    try:
        for index, item in enumerate(items):
            try:
                question_result = process_question(
                    client,
                    item,
                    index
                )

                output["questions"].append(question_result)
            except Exception as error:
                logging.exception(
                    "Question %s failed",
                    index
                )

                output["questions"].append({
                    "question_index": index,
                    "question": item.get("question"),
                    "status": "error",
                    "error": str(error),
                    "results": []
                })

            # Save after every question so completed work survives
            # a later question failure.
            output["run_updated_utc"] = datetime.now(
                timezone.utc
            ).isoformat()

            save_output(output)

    finally:
        client.close()

    output["run_finished_utc"] = datetime.now(timezone.utc).isoformat()

    save_output(output)
    logging.info("Results saved to %s", OUTPUT_FILE)


if __name__ == "__main__":
    main()
