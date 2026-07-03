import requests
import json
from app.config import OLLAMA_API_URL, OLLAMA_MODEL
from app.LLM_Code_Review.prompt import code_review_prompt
from app.LLM_Code_Review.get_ceo_rules import load_ceo_rules


def ai_evaluation(changed_files):
    # main_branch_code = changed_files[0]["main_branch_code"]
    # pr_branch_code = changed_files[0]["pr_branch_code"]
    # diff_code = changed_files[0]["patch"]
    # file_name = changed_files[0]["filename"]

    main_branch_code = []

    for file in changed_files:
        for key,value in file.items():
            if key == "filename":
                main_branch_code.append({})


    # print("---------------------------------------")
    # print("---------------------------------------")
    # print("---------------------------------------")
    # print("main_branch_code: ",main_branch_code)
    # print("pr_branch_code: ",pr_branch_code)


    print("LLM is reviewig code.............")

    prompt = code_review_prompt(main_branch_code, pr_branch_code, diff_code, file_name, load_ceo_rules())

    # print(f"\n Prompt is: \n {prompt}")

    llm_response = requests.post(
        OLLAMA_API_URL,
        json={
            "model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.1},
        },
        timeout=180,
    )
    llm_response.raise_for_status()

    print("/////////////////////////////////////////////////////////")
    # print(f"checking the actual response of the LLM: \n {llm_response}")
    print("/////////////////////////////////////////////////////////")



    llm_response_json = llm_response.json()
    print(f"checking LLM response here :\n {llm_response_json}")
    evaluation_result = llm_response_json.get("message", {}).get("content")

    print(f"result of LLM is: {evaluation_result}")
    
    if not evaluation_result:
        raise ValueError("Ollama returned an empty review")

    try:
        review = json.loads(evaluation_result)
    except json.JSONDecodeError as error:
        raise ValueError("Ollama returned invalid review JSON") from error

    if not isinstance(review, dict):
        raise ValueError("The generated review must be a JSON object")

    verdict = str(review.get("verdict", "FAIL")).upper()
    review["verdict"] = verdict if verdict in {"PASS", "FAIL"} else "FAIL"
    return review



