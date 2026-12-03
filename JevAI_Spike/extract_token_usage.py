import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_LOC = DATA_DIR / "output.json"

def get_jev_usage_data():
    dict_of_magic_and_eternal_happiness = {}
    with open(OUTPUT_LOC, 'r') as f:
        dict_of_magic_and_eternal_happiness = json.load(f)

    questions:list[dict] = dict_of_magic_and_eternal_happiness['questions']


    for question in questions:
        jev_usage = question.get('jev_usage', 'N/A')
        if jev_usage == 'N/A':
            print('N/A')
        else: print(jev_usage['input_tokens'])

get_jev_usage_data()
