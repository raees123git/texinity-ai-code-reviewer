import json
import requests
from typing import Any
from urllib.parse import urlparse
from fastapi import APIRouter, Request, BackgroundTasks
from app.config import GITHUB_TOKEN
from app.rag.pipeline import get_diff_code

router = APIRouter()



def post_review_summary(
    pr_data: dict[str, Any],
    review: dict[str, Any],
) -> None:
    repository = pr_data["repository"]["full_name"]
    pr_number = pr_data["number"]

    comment_url = (
        f"https://api.github.com/repos/"
        f"{repository}/issues/{pr_number}/comments"
    )

    summary = review.get("summary", "No review summary generated.")
    verdict = review.get("verdict", "UNKNOWN")

    comment_body = (
        "## AI Code Review\n\n"
        f"**Verdict:** {verdict}\n\n"
        f"**Summary:** {summary}"
    )

    response = requests.post(
        comment_url,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        json={"body": comment_body},
        timeout=30,
    )
    response.raise_for_status()







def fetch_pr_diff(diff_url: str) -> str:
    """
    Fetches the code diff from a pull request URL.
    """
    parsed_url = urlparse(diff_url)
    if parsed_url.scheme != "https" or parsed_url.hostname not in {"github.com", "api.github.com"}:
        raise ValueError("Refusing to send credentials to a non-GitHub diff URL")

    headers = {"Accept": "application/vnd.github.v3.diff"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    response = requests.get(diff_url, headers=headers, timeout=30)
    response.raise_for_status()  # Raise an exception for bad status codes
    return response.text

def process_pull_request(pr_data: dict[str, Any]) -> dict[str, Any] | None:
    try:
        diff_url = pr_data["pull_request"]["diff_url"]
        pr_number = pr_data["number"]
        
        print(f"\n--- New Pull Request #{pr_number} Detected! ---")
        print(f"Downloading code changes from: {diff_url}")
        print("=================================================")
        
        code_diff = fetch_pr_diff(diff_url)

        print("\n=== FETCHED CODE CHANGES ===")
        print(code_diff)
        print("============================\n")

        print("diff code have go into rag pipeline")
        
        review = get_diff_code(code_diff)

        post_review_summary(
            pr_data=pr_data,
            review=review,
            )

    except requests.exceptions.RequestException as e:
        print(f"Error fetching PR diff: {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None


@router.post("/webhook")
async def github_webhook_endpoint(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    payload = await request.json()
    action = payload.get("action")

    # process_pull_request(payload)
    
    # Listen only when a PR is opened or updated with new code
    if action in ["opened", "synchronize"]:
        background_tasks.add_task(process_pull_request, payload)
        return {"status": "Successfully triggered code fetch task"}
        
    return {"status": "Event ignored"}
