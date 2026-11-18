import json
import os
from dotenv import load_dotenv
load_dotenv()
JEV_KEY     = os.getenv('JEV_KEY'   , 'missing')
GEMINI_KEY  = os.getenv('GEMINI_KEY', 'missing')

"""
Goals
Live track token usage for both but specifically for JevAI. 
Keep track of output results and money cost per token.

For this, Gemini does the following
- Takes in the following as context (prompt)
    - question
    - sample answer
    - list of student submissions
    - possibly instructor injected context (?)
    (This data for this demo will be stored as a json for simplicity)
- Is tasked with making rubric categories for the questions. For example, if the input was:
    - {
        question: "Given a variable in python: L = ["Hello,", "Everyone.", "12345"], reverse each element in the list using a high order function.",
        sample_ans: "list(map(lambda x : x[::-1], L))",
        student_submissions: ["list(map(lambda x : x[::-1], L))", "map(lambda x : x[::-1], L)", list(map(x[::-1], L))]
    }
    - The task would be, "Generate a list of grading categories for question: [question], given answer: [answer], with students submissions ...[student_submissions]"
        - The task should emphasis the use of student submissions to shape a "fair" rubric.
- Based on the task it would be instructed (and validated) to respond in a json-parsable format containing a list of the generated categories.

Jev's job then becomes the following:
- For each student submission
    - For each given rubric category:
        - Score the student 
"""