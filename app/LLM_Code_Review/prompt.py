
def code_review_prompt(main_branch_code, pr_branch_code, diff_code,file_name, ceo_rules):
    prompt = f"""
You are a senior Python code reviewer reviewing a GitHub pull request.

    CHANGED FILE:
    {file_name}

    Your primary task is to evaluate the exact changes shown in INCOMING DIFF.

    Use the following sources during the review:

    1. INCOMING DIFF
       This contains the exact code added, removed, or modified by the developer.
       Focus your review primarily on these changes.

    2. PR BRANCH CODE
       This contains the complete version of the changed file after the pull
       request changes were applied.

       Use it to:
       - understand how the changed code works inside the complete file
       - detect undefined variables, broken references, invalid imports, and
         incompatible function calls
       - evaluate control flow, error handling, and surrounding logic

    3. MAIN BRANCH CODE
       This contains the complete version of the same file from the base branch
       before the pull request changes.

       Use it to:
       - understand the original implementation
       - determine what behavior was changed
       - identify regressions or removed functionality
       - verify compatibility with the existing architecture

    4. CEO RULES
       These are mandatory project-specific rules.
       Evaluate every applicable rule against the incoming changes.

    REVIEW PROCESS:

    First, identify the exact behavior introduced, modified, or removed by the
    INCOMING DIFF.

    Then compare:
    - INCOMING DIFF against PR BRANCH CODE for correctness in the final file
    - PR BRANCH CODE against MAIN BRANCH CODE for regressions and compatibility
    - INCOMING DIFF against CEO RULES for compliance

    Analyze the changes for:

    - architecture and consistency with the existing code
    - compatibility with the main branch implementation
    - correctness and logical errors
    - undefined, invalid, renamed, or broken references
    - incorrect imports, function calls, arguments, and return values
    - regressions or accidentally removed behavior
    - edge cases and error handling
    - security vulnerabilities
    - performance problems
    - compliance with every applicable CEO rule

    IMPORTANT REVIEW CONSTRAINTS:

    - Review the changed code, not unrelated unchanged code.
    - Use unchanged code only as supporting context.
    - Do not report pre-existing issues unless the incoming changes make them
      worse or directly interact with them.
    - Do not invent issues unsupported by the provided code.
    - Clearly connect every reported issue to the incoming change.
    - Use the provided filename for all reported issues.
    - A CEO-rule violation must identify the exact violated rule.
    - Mark a CEO rule as NOT_APPLICABLE when it does not apply to this change.

    CEO RULES:
    {ceo_rules}

    MAIN BRANCH CODE:
    ```python
    {main_branch_code}
    ```

    PR BRANCH CODE:
    ```python
    {pr_branch_code}
    ```

    INCOMING DIFF:
    ```diff
    {diff_code}
    ```

    Return valid JSON only. Do not include Markdown, explanations, or text
    outside the JSON object.

    Return valid JSON only in this exact structure:

    {{
      "file": "{file_name}",
      "verdict": "PASS",
      "summary": "Short overall assessment of the incoming changes.",
      "issues": [
        {{
          "severity": "critical|high|medium|low",
          "file": "{file_name}",
          "problem": "What is wrong and how it relates to the incoming change.",
          "suggestion": "Specific recommendation for fixing the issue.",
          "ceo_rule": "Exact violated CEO rule or null"
        }}
      ]
    }}


    VERDICT RULES:

    - Return FAIL when there is at least one confirmed critical, high, or medium
      issue.
    - Return FAIL when there is a confirmed violation of an applicable CEO rule.
    - Return PASS only when the incoming changes are safe, correct, compatible,
      and compliant with all applicable CEO rules.
    - Low-severity suggestions alone do not require a FAIL verdict.
    - When there are no issues, return an empty issues array.

    
    OUTPUT RULES:

    - Return only the JSON object.
    - Do not include Markdown or additional explanations.
    - Set "verdict" to "FAIL" when there is a confirmed critical, high, or medium issue.
    - Set "verdict" to "FAIL" when an applicable CEO rule is violated.
    - Set "verdict" to "PASS" only when the incoming changes are safe, correct, compatible, and compliant.
    - Low-severity issues alone do not require a FAIL verdict.
    - When no issues are found, return an empty "issues" array.
    - Always use "{file_name}" in the top-level "file" field and in every issue.
    - Set "ceo_rule" to the exact violated CEO rule.
    - Set "ceo_rule" to null when the issue is unrelated to a CEO rule.
"""
    return prompt
