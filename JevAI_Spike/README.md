# Generative-to-Structured Tech Test
Just in case I forget:
```bat 
cd .\JevAI_Spike\; .venv\Scripts\activate
```

If any import fails or smth like that:
>python -m pip install -U google-genai

## First Test: Grading-esque Flow
Gemini used to create an entire sample rubric given the question, sample answer, list of student submissions
Jev is given this rubric and is asked to score based on it

### Goals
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
    - For each given rubric category: (Preferably in batch if possible)
        - Score the student for a given rubric category based on how accurate the category is to a student's answer

The program should compile these result together in a list in the same order as the list of student submissions so the 0th submission refers to the 0th "output"?

### Results from rubric_model.py
Gemini struggled, a lot. 

Gemini always receives the following as it's system prompt:
```py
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
```

Do note, it never has a specified limit or range for the amount of categories it should create. This was done intentionally to test how many it determined were needed based on the submissions.

Outright I will mention Gemini is an issue for two reasons that boil that to the 2nd reason. 
1. It takes SO long. (Read table below)
2. High demand. Gemini, being a well known free-to-use model, constantly experiences high demand volumes at any given moment in a day. These temporary demand spikes can last quite awhile and when severe, return a status 503, unavailable.

**Gemini Based-Statistics**
| Question # | # of Generated Categories | Time Spent Processing (seconds) | Errors (if any) 
|----------|----------|----------|----------|
| 0   | 3   | 12 | N/A   |
| 1   | 2   | 144   | N/A   |
| 2   | 2   | 10   | N/A   |
| 3   | 2   | 126   | N/A   |
| 4   | 2   | 260   | N/A   |
| 5   | 2   | 15   | N/A   |
| 6   | N/A   | N/A   | 503 (high demand: UNAVAILABLE)   |
| 7   | 2   | 117   | N/A   |
| 8   | 2   | 140  | N/A   |
| 9   | 2   | 18   | N/A   |
| 10   | 2   | 30 | N/A   |
| 11   | 2   | 15   | N/A   |
| 12   | 2   | 20   | N/A   |
| 13  | 2   | 25   | N/A   |
| 14   | 2   | 13   | N/A   |
| 15   | N/A   | > 400   | Never finished execution. (Process Manually Killed)   |



It is worth noting there are 23 test total, but whilst testing Q15, I had to close my laptop to go somewhere else, so I stopped the execution manually there.




