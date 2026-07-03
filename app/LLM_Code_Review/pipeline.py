from app.LLM_Code_Review.ai_evaluator import ai_evaluation

def run_review_pipeline(all_files):
    return ai_evaluation(all_files)
