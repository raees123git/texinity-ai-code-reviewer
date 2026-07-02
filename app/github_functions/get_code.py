import os
import time
import jwt
import requests
from typing import Any
from fastapi import HTTPException
from dotenv import load_dotenv

from app.LLM_Code_Review.pipeline import run_review_pipeline

load_dotenv()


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


import requests
import base64


def fetch_diff_code_files(
    repository: str,
    pr_number: int,
    base_sha: str,
    head_sha: str,
    headers: dict,
):

    files_url = f"https://api.github.com/repos/{repository}/pulls/{pr_number}/files"

    response = requests.get(
        files_url,
        headers=headers,
        timeout=30
    )

    if response.status_code != 200:
        print("Failed to fetch changed files.")
        print(response.text)
        return []

    changed_files = response.json()

    all_files = []

    for file in changed_files:

        filename = file["filename"]
        status = file["status"]
        patch = file.get("patch", "")
        main_branch_code = None
        pr_branch_code = None

        # -------------------------
        # Fetch main(base) file
        # -------------------------

        if status in ["modified", "removed"]:

            base_branch_url = (
                f"https://api.github.com/repos/{repository}"
                f"/contents/{filename}?ref={base_sha}"
            )

            main_branch_code = requests.get(
                base_branch_url,
                headers=headers,
                timeout=30
            )

            if main_branch_code.status_code == 200:
                base_json = main_branch_code.json()

                main_branch_code= base64.b64decode(
                    base_json["content"]
                ).decode("utf-8")

        # -------------------------
        # Fetch PR_branch_code file
        # -------------------------

        if status in ["modified", "added"]:

            pr_branch_code_url = (
                f"https://api.github.com/repos/{repository}"
                f"/contents/{filename}?ref={head_sha}"
            )

            pr_branch_response = requests.get(
                pr_branch_code_url,
                headers=headers,
                timeout=30
            )

            if pr_branch_response.status_code == 200:
                pr_branch_json = pr_branch_response.json()

                pr_branch_code = base64.b64decode(
                    pr_branch_json["content"]
                ).decode("utf-8")

        # -------------------------
        # Renamed file
        # -------------------------

        if status == "renamed":

            old_name = file["previous_filename"]

            before_url = (
                f"https://api.github.com/repos/{repository}"
                f"/contents/{old_name}?ref={base_sha}"
            )

            after_url = (
                f"https://api.github.com/repos/{repository}"
                f"/contents/{filename}?ref={head_sha}"
            )

            before_response = requests.get(before_url, headers=headers)
            after_response = requests.get(after_url, headers=headers)

            if before_response.status_code == 200:
                main_branch_code = base64.b64decode(
                    before_response.json()["content"]
                ).decode("utf-8")

            if after_response.status_code == 200:
                pr_branch_code = base64.b64decode(
                    after_response.json()["content"]
                ).decode("utf-8")

# //////////////////////////////////////////////////////////////////////////////////////////

        all_files.append({
            "filename": filename,
            "status": status,
            "patch": patch,
            "main_branch_code": main_branch_code,
            "pr_branch_code": pr_branch_code
        })

    print(all_files)
    print("/////////////////")
    print(f"main branch is as follows: \n {all_files[0]['main_branch_code']}")
    print("\n/////////////////")
    print(f"PR branch is as follows: \n {all_files[0]['pr_branch_code']}")
    print("\n/////////////////")
    print(f"diff code is as follows: \n {all_files[0]['patch']}")


    return all_files



def process_pull_request(pr_data: dict[str, Any], token: str) -> None:
    # ----------------------------------------
    # STEP 1: Extract information from the webhook payload
    # ----------------------------------------

    # Repository name in "owner/repo" format.
    # Example: "raees123git/calculator"
    repository = pr_data["repository"]["full_name"]

    # SHA (commit hash) of the latest commit in the PR branch.
    # We'll later use this to fetch the "after" version of files.
    head_sha = pr_data["pull_request"]["head"]["sha"]

    # SHA of the latest commit in the base branch (usually main).
    # We'll later use this to fetch the "before" version of files.
    base_sha = pr_data["pull_request"]["base"]["sha"]

    # GitHub-generated URL that returns the diff.
    diff_url = pr_data["pull_request"]["diff_url"]

    # Pull Request number.
    # Example: PR #24
    pr_number = pr_data["number"]

    # ----------------------------------------
    # STEP 2: Common GitHub headers
    # ----------------------------------------

    headers = {
        # GitHub App installation token
        "Authorization": f"Bearer {token}",

        # Tell GitHub we expect JSON responses
        "Accept": "application/vnd.github+json",

        # GitHub API version
        "X-GitHub-Api-Version": "2022-11-28",
    }

    # ----------------------------------------
    # STEP 3: Create a Check Run
    # ----------------------------------------

    check_url = f"https://api.github.com/repos/{repository}/check-runs"

    check_payload = {
        "name": "Texinity AI Code Reviewer",
        "head_sha": head_sha,
        "status": "in_progress",
        "started_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    }

    try:
        check_response = requests.post(
            check_url,
            headers=headers,
            json=check_payload,
            timeout=15
        )

        check_response.raise_for_status()

        # check_run_id = check_response.json()["id"]

    except Exception as e:
        print(e)
        return

    # ----------------------------------------
    # STEP 4: Main Processing
    # ----------------------------------------

    try:

        print(f"\nPR #{pr_number}")
        print(f"Repository : {repository}")
        print(f"Base SHA   : {base_sha}")
        print(f"Head SHA   : {head_sha}")

        # ----------------------------------------
        # Fetch the changed files
        # ----------------------------------------

        changed_files = fetch_diff_code_files(
            repository,
            pr_number,
            base_sha,
            head_sha,
            headers
        )


        run_review_pipeline(changed_files)


        
    except Exception as e:
        print(e)


