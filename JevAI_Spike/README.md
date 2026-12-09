# Generative-to-Structured Tech Test
Just in case I forget:
> cd .\JevAI_Spike\ ; .venv\Scripts\activate

If any import fails or smth like that:
>python -m pip install -U google-genai
python -m pip install -U dotenv 

## First Run: Grading-esque Flow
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

**Jev**
For the first run, I only had logging for gemini token usage per request. So no fancy table here.
Overall Jev used 51,397 Tokens, across 60 requests. 
So roughly **856.617** tokens per request. 

Cost is $0.042 per million tokens
I felt like using latex in markdown so here's the general formula (mostly for me since i forgot it already)
$$
\text{Cost} = \frac{\text{Tokens}}{1,000,000} \times 0.042
$$
Total cost: \$0.00216
Approximate cost per request: \$0.000036

So uh, not really that much

## Second Run: Nothing Changes
Gemini experienced high demand on every question.
> ./data/HorridFailure.json 

## Third Run: Gemini Super Death
It unfortunately passed away due to exceeded quota usage from all the good status code 503s it gave me
> ./data/QuotaExceededFailure.json

## Fourth Run: Hope
Gemini Model changed from gemini-3.8-flash  -> gemini-3.5-flash-lite
Technically a downgrade, but the request per minute limit is 15 not 5.

All test completed some failed, most passed.

**Gemini**
| Question # | # of Generated Categories | Time Spent Processing (seconds) | Errors (if any) 
|----------|----------|----------|----------|
| 0   | 3   | 7.5 | N/A   |
| 1   | 2   | 5.67   | N/A   |
| 2   | N/A   | N/A   | 503   |
| 3   | N/A | N/A | 503   |
| 4   | 2   | 6.13   | N/A   |
| 5   | N/A   | N/A   | 503   |
| 6   | 3 | 6.4 | N/A   |
| 7   | 2   | 6.7   | N/A   |
| 8   | 2   | 7.7 | N/A   |
| 9   | N/A | N/A   | 503   |
| 10   | N/A   | N/A | 503   |
| 11   | 2   | 1.89   | N/A   |
| 12   | 3   | 2.76 | N/A   |
| 13  | 3 | 7.46   | N/A   |
| 14   | 3 | 5.51   | N/A   |
| 15   | 2   | 7.19   | N/A   |
| 16   | N/A   | N/A   | 503   |
| 17   | N/A   | N/A   | 503   |
| 18   | 3   | 2.33   | N/A   |
| 19   | N/A   | N/A   | 503   |
| 20   | 3   | 6.4   | N/A   |
| 21   | 3   | 6.8   | N/A   |
| 22   | N/A   | N/A   | 503   |
| 23   | 2   | 5.79   | N/A   |

**Jev**
| Question # | Tokens Used | t1 | t2 | t3 | t4 | t5 | overall time |
|----------|----------|----------|----------|----------|----------|----------|----------|
| 0  | 4138 | 0.40 | 0.32 | 0.35 | 0.35 | 0.33 | 1.75 |
| 1  | 3588 | 0.61 | 0.36 | 0.46 | 0.35 | 0.33 | 2.11 |
| 2  | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 3  | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 4  | 3798 | 0.43 | 0.31 | 0.29 | 0.36 | 0.36 | 1.75 |
| 5  | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 6  | 4270 | 0.35 | 0.36 | 0.32 | 0.46 | 0.35 | 1.85 |
| 7  | 3545 | 0.37 | 0.32 | 0.36 | 0.35 | 0.36 | 1.75 |
| 8  | 3799 | 0.41 | 0.39 | 0.39 | 0.35 | 0.92 | 2.47 |
| 9  | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 10 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 11 | 3712 | 0.38 | 0.32 | 0.30 | 0.38 | 0.36 | 1.74 |
| 12 | 5020 | 0.35 | 0.30 | 0.33 | 0.38 | 0.34 | 1.71 |
| 13 | 4541 | 0.41 | 0.37 | 0.35 | 0.39 | 0.34 | 1.87 |
| 14 | 4380 | 0.42 | 0.40 | 0.35 | 0.36 | 0.36 | 1.88 |
| 15 | 3635 | 0.40 | 0.31 | 0.32 | 0.66 | 0.37 | 2.07 |
| 16 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 17 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 18 | 4473 | 0.49 | 0.42 | 0.37 | 0.37 | 0.39 | 2.05 |
| 19 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 20 | 4343 | 0.42 | 0.34 | 0.33 | 0.32 | 0.40 | 1.82 |
| 21 | 4562 | 0.37 | 0.38 | 0.30 | 0.31 | 0.33 | 1.70 |
| 22 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| 23 | 3500 | 0.37 | 0.31 | 0.34 | 0.37 | 0.34 | 1.73 |


### Jev Cost Statistics
Across the 24 questions, Jev successfully processed 15, accumulating 63,304 tokens. The remaining 9 questions failed due to Gemini's 503 errors and therefore were not processed by Jev.

Using the pricing rate of $0.042 per million tokens:
$$
\text{Total Cost} =
\frac{63,304}{1,000,000} \times 0.042
= 0.002658768
$$

This puts the total processing cost at approximately $0.00266, or about a quarter of a cent.

### Post Sponsor Meet Results 
The sponsor expressed that although this was impressive, it lacked the "human in the loop" aspect he was envisioning. Although, this finds trends, it uses the trends to make a rubric which is not what the sponsor wanted. What the sponsor wanted to acheive was a statistical analysis of the trend data found. In particular, by using (PSA) Principle Component Analysis on the trends found. (The scores are contributed by Jev)



