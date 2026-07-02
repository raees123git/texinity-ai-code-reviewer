import requests
from app.config import OLLAMA_API_URL, OLLAMA_MODEL
from app.LLM_Code_Review.prompt import prompt

def ai_evaluation(changed_files):
    main_branch_code = changed_files["main_branch_code"]
    pr_branch_code = changed_files["pr_branch_code"]
    diff_code = changed_files["patch"]

    prompt = prompt

    llm_response = requests.post