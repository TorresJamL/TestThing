# Generative and JevAI Demo Program
Demo program for how the pipeline of generated categories to JevAI scoring should operate.

## How to use
First clone the repo with `
> git clone "https://github.com/TorresJamL/TestThing.git"

Then set up a virtual python environment as so:
> python -m venv venv

Depending on your operating system do: 
| Windows (cmd) | Windows (pwshell) | Linux | Mac |
|-|-|-|-
| venv\Scripts\activate              | venv\Scripts\Activate.ps1                  | source venv/bin/activate      | source venv/bin/activate    |

this will activate the virtual environment.
To deactivate it, do:
> deactivate

The needed packages can be installed as so:
> pip install -r requirements.txt

All of this should be in the root of the cloned repo.

Then you can run the individual python scripts with:
>python JevAI_PCA/main.py
python JevAI_Spike/rubric_model.py

