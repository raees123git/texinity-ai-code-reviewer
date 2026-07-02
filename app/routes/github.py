from fastapi import APIRouter, Request, BackgroundTasks

from app.github_functions.get_code import get_installation_access_token, process_pull_request

from dotenv import load_dotenv

load_dotenv()

router = APIRouter()



@router.post("/webhook")
async def github_webhook_endpoint(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    payload = await request.json()
    action = payload.get("action")
    print(f"action is {action}")
    # print(f"\n--- Webhook Event Received: Action='{action}' ---")

    # # 1. Identify and label Check Suite / Check Run requests clearly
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
    if "pull_request" in payload and action in ["opened", "reopened", "synchronize"]:
        installation_id = payload["installation"]["id"]
        print(f"🚀 SUCCESS: True PR code diff payload detected for Installation ID: {installation_id}")
        
        # Resolve short-lived token using your key
        token = get_installation_access_token(installation_id)
        
        # Dispatch processing pipeline safely to background tasks
        background_tasks.add_task(process_pull_request, payload, token)
        return {"status": "Successfully triggered App code fetch task"}
        
    print("ℹ️ Ignored: Payload is a non-actionable lifecycle event (e.g., closed, edited, labeled).")
    # return {"status": "Event acknowledged but target parameters skipped"}

