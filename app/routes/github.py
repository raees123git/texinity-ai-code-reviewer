import os
import time
import jwt
import requests
from typing import Any
from urllib.parse import urlparse
from fastapi import APIRouter, Request, BackgroundTasks, HTTPException
from app.rag.pipeline import rag_pipeline
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

# Read GitHub App configuration from environment variables (.env)
APP_ID = os.getenv("GITHUB_APP_ID")
PRIVATE_KEY_PATH = os.getenv("PRIVATE_KEY_PATH")


def get_installation_access_token(installation_id: int) -> str:
    """
    Exchanges the GitHub App private key (.pem) for a temporary 1-hour 
    installation access token.
    """
    if not APP_ID or not PRIVATE_KEY_PATH:
        raise ValueError("Missing GITHUB_APP_ID or PRIVATE_KEY_PATH in environment settings.")

    with open(PRIVATE_KEY_PATH, "r") as f:
        private_key = f.read()

    # Generate JSON Web Token (JWT) signed with RSA Private Key
    payload = {
        "iat": int(time.time()) - 60,   # 1 min buffer for clock drift
        "exp": int(time.time()) + 540,  # Valid for 9 minutes
        "iss": APP_ID
    }
    jwt_token = jwt.encode(payload, private_key, algorithm="RS256")

    url = f"https://api.github.com/app/installations/{installation_id}/access_tokens"
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Accept": "application/vnd.github+json"
    }
    
    response = requests.post(url, headers=headers, timeout=10)
    if response.status_code == 201:
        return response.json()["token"]
    else:
        raise HTTPException(status_code=500, detail=f"Failed to fetch App token: {response.text}")


def fetch_pr_diff(diff_url: str, token: str) -> str:
    """
    Fetches the code diff from a pull request URL using the installation token.
    """
    parsed_url = urlparse(diff_url)
    if parsed_url.scheme != "https" or parsed_url.hostname not in {"github.com", "api.github.com"}:
        raise ValueError("Refusing to send credentials to a non-GitHub diff URL")

    headers = {
        "Accept": "application/vnd.github.v3.diff",
        "Authorization": f"Bearer {token}"
    }
    response = requests.get(diff_url, headers=headers, timeout=30)
    response.raise_for_status() 
    return response.text


def process_pull_request(pr_data: dict[str, Any], token: str) -> None:
    repository = pr_data["repository"]["full_name"]
    head_sha = pr_data["pull_request"]["head"]["sha"]
    diff_url = pr_data["pull_request"]["diff_url"]
    pr_number = pr_data["number"]
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    # 1. Start the Check Run (Triggers the live processing animation on GitHub)
    check_url = f"https://api.github.com/repos/{repository}/check-runs"
    check_payload = {
        "name": "Texinity AI Code Reviewer",
        "head_sha": head_sha,
        "status": "in_progress",
        "started_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    }
    
    try:
        check_response = requests.post(check_url, headers=headers, json=check_payload, timeout=15)
        check_response.raise_for_status()
        check_run_id = check_response.json().get("id")
    except Exception as e:
        print(f"Failed to initiate GitHub Check Run visualization: {e}")
        return

    try:
        print(f"\n--- New Pull Request #{pr_number} Detected via GitHub App! ---")
        print(f"Downloading changes from: {diff_url}")
        
        # 2. Grab code diff using App permissions
        code_diff = fetch_pr_diff(diff_url, token)
        
        print("Diff captured successfully. Running local RAG processing pipeline...")
        print(f"fetch diff code is as follows:\n {code_diff} \n")
        
        # 3. Process changes through your local Ollama/Qdrant logic
        review = rag_pipeline(code_diff)

        summary = review.get("summary", "No review summary generated.")
        verdict = review.get("verdict", "UNKNOWN")

        comment_body = (
            "## 🤖 Texinity AI Code Review\n\n"
            f"**Verdict:** {verdict}\n\n"
            f"**Summary:** {summary}"
        )

        check_conclusion = "failure" if review.get("verdict") == "FAIL" else "success"

        # 4. Finish the Check Run -> Submits the layout as a green checkmark item
        final_payload = {
            "status": "completed",
            "conclusion": check_conclusion,
            "completed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            "output": {
                "title": f"Review Status: {verdict}",
                "summary": comment_body
            }
        }
        requests.patch(f"{check_url}/{check_run_id}", headers=headers, json=final_payload, timeout=15)
        print(f"Successfully posted review summary to PR #{pr_number} via Checks UI!")

    except Exception as e:
        print(f"An unexpected error occurred during execution: {e}")
        # Mark check run as failed on GitHub if code execution breaks down locally
        error_payload = {
            "status": "completed",
            "conclusion": "failure",
            "output": {
                "title": "Pipeline Interrupted",
                "summary": f"The automated review engine hit a terminal processing barrier:\n```text\n{str(e)}\n```"
            }
        }
        requests.patch(f"{check_url}/{check_run_id}", headers=headers, json=error_payload, timeout=15)



@router.post("/webhook")
async def github_webhook_endpoint(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    payload = await request.json()
    action = payload.get("action")

    print(f"\n--- Webhook Event Received: Action='{action}' ---")

    # 1. Identify and label Check Suite / Check Run requests clearly
    if "check_suite" in payload:
        print(f"⚙️ Check Suite Event detected (Action: {action}). GitHub is setting up the automated check slot on the PR screen.")
        return {"status": "Check suite acknowledged"}
        

    # 2. Check for missing installation metadata safely
    if "installation" not in payload or "id" not in payload["installation"]:
        # Find out what this event actually is
        sender = payload.get("sender", {}).get("login", "Unknown User")
        repo_name = payload.get("repository", {}).get("full_name", "Unknown Repo")
        
        print(f"⚠️ System Sync Event from '{sender}' on '{repo_name}' (Lacks installation ID -> Safely Ignored).")
        return {"status": "Event ignored: No installation configuration found."}



    # 3. Check if this is an actionable Pull Request event
    if "pull_request" in payload and action in ["opened", "synchronize"]:
        installation_id = payload["installation"]["id"]
        print(f"🚀 SUCCESS: True PR code diff payload detected for Installation ID: {installation_id}")
        
        # Resolve short-lived token using your key
        token = get_installation_access_token(installation_id)
        
        # Dispatch processing pipeline safely to background tasks
        background_tasks.add_task(process_pull_request, payload, token)
        return {"status": "Successfully triggered App code fetch task"}
        
    print("ℹ️ Ignored: Payload is a non-actionable lifecycle event (e.g., closed, edited, labeled).")
    return {"status": "Event acknowledged but target parameters skipped"}






























# @router.post("/webhook")
# async def github_webhook_endpoint(
#     request: Request,
#     background_tasks: BackgroundTasks,
# ) -> dict[str, str]:
#     payload = await request.json()
#     action = payload.get("action")

#     print(f"\n--- Webhook Event Received: Action='{action}' ---")

#     # # 1. Check for installation metadata safely first
#     # if "installation" not in payload or "id" not in payload["installation"]:
#     #     print("⚠️ Ignored: Missing installation metadata dictionary structure.")
#     #     return {"status": "Event ignored: No installation configuration found."}

#     # # 2. Check if this is an actionable Pull Request event
#     # if "pull_request" in payload and action in ["opened", "synchronize"]:
#     #     installation_id = payload["installation"]["id"]
#     #     print(f"✅ Valid PR event found for Installation ID: {installation_id}")
        
#     #     # Resolve short-lived token using your key
#     #     token = get_installation_access_token(installation_id)
        
#     #     # Dispatch processing pipeline safely to background tasks
#     #     background_tasks.add_task(process_pull_request, payload, token)
#     #     return {"status": "Successfully triggered App code fetch task"}
        
#     # print("ℹ️ Ignored: Payload is missing actionable pull_request key or correct action.")
#     return {"status": "Event acknowledged but target parameters skipped"}