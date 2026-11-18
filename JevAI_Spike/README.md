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

"The question category 'Score' is particularly relevant for our project, since Jev is meant to assess how strongly a student’s response matches a given rubric category." 
| Question | Sample Answer | Generated Category | Generated Category 
|----------|----------|----------|----------|
| Cell 1   | Cell 2   | Cell 3   | Cell 3   |
| Cell 4   | Cell 5   | Cell 6   | Cell 6   |
