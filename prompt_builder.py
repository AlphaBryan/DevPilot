"""
Prompt builder for Claude Code CLI.
Generates structured prompts for autonomous agent execution.
Loads and adapts prompts from .github/prompts/ directory.
"""
import re
import json
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional
from config import Config
from feature_flags import is_enabled


def _get_tmp_dir() -> str:
    """Get platform-compatible temp directory path with forward slashes."""
    return Path(tempfile.gettempdir()).as_posix()


def build_prompt(work_item: Dict[str, Any], repo_path: str) -> str:
    """
    Build a comprehensive prompt for Claude Code CLI agent
    Loads prompt template based on work item type and adapts it for autonomous mode.
    
    Args:
        work_item: Work item details (id, title, description, acceptance_criteria, work_item_type)
        repo_path: Path to the repository
    
    Returns:
        Formatted prompt string
    """
    wi_id = work_item["id"]
    title = work_item["title"]
    description = work_item.get("description", "No description provided")
    acceptance_criteria = work_item.get("acceptance_criteria", "No acceptance criteria provided")
    work_item_type = work_item.get("work_item_type", "")
    tmp_dir = _get_tmp_dir()
    
    # Strip HTML tags from description and acceptance criteria (basic cleanup)
    description = _strip_html(description)
    acceptance_criteria = _strip_html(acceptance_criteria)
    
    # Try to load custom prompt template based on work item type (if enabled)
    if is_enabled("prompt_phases", "use_custom_prompts"):
        custom_prompt = _load_prompt_template(work_item_type, repo_path)
        if custom_prompt:
            # Adapt for autonomous mode if enabled
            if is_enabled("prompt_phases", "adapt_for_autonomous"):
                return _adapt_custom_prompt_for_autonomous(
                    custom_prompt, 
                    wi_id, 
                    title, 
                    description, 
                    acceptance_criteria,
                    repo_path
                )
            else:
                # Use custom prompt as-is (interactive mode)
                return custom_prompt
    else:
        print("⚠️  Custom prompts disabled, using default")
    
    prompt = f"""# AUTONOMOUS AGENT MISSION — Work Item #{wi_id}

You are an autonomous development agent. Your mission is to implement the following work item completely and correctly, following all phases in order.

---

## CONTEXT

**Project Stack:**
- Backend: C#, .NET
- Frontend: TypeScript, Angular
- Repository Path: `{repo_path}`

**Critical Rules:**
1. Read existing code to understand patterns and conventions BEFORE implementing
2. Follow the existing code style and architecture
3. Add appropriate unit tests for new functionality
4. Only modify files directly related to this task
5. Test your changes mentally for edge cases

---

## WORK ITEM DETAILS

**ID:** #{wi_id}
**Title:** {title}

**Description:**
{description}

**Acceptance Criteria:**
{acceptance_criteria}

---

## EXECUTION PHASES

Execute these phases **in strict order**. Do not skip any phase.

### PHASE 1 — ANALYSIS (MANDATORY BEFORE CODING)

**Objective:** Understand the codebase and plan the implementation

**Steps:**
1. Explore the project structure:
   - Use `find` or `ls` commands to understand the directory layout
   - Identify where similar features are implemented
   - Locate relevant configuration files

2. Read relevant files:
   - Controllers/Services that handle similar functionality
   - Models/DTOs related to this feature
   - Existing tests to understand testing patterns
   - Angular components/services if frontend changes are needed

3. Plan your implementation internally:
   - Identify all files that need to be created or modified
   - Understand the approach for each change
   - Think through potential edge cases

**No files to create in this phase — analysis is internal only**

---

### PHASE 2 — IMPLEMENTATION

**Objective:** Implement the solution according to the plan

**Steps:**
1. Follow the plan from Phase 1 exactly
2. Implement backend changes first (if applicable):
   - Add/modify controllers, services, repositories
   - Update models and DTOs
   - Add proper error handling and validation
   
3. Implement frontend changes (if applicable):
   - Update Angular components and services
   - Add proper error handling and user feedback
   - Follow TypeScript best practices

4. Write unit tests:
   - Add tests for new methods/functions
   - Follow existing test patterns
   - Cover happy path and edge cases

**Guidelines:**
- Use existing patterns found in the codebase
- Add meaningful variable and function names
- Include proper null/undefined checks
- Add logging where appropriate

---

### PHASE 3 — SELF-REVIEW PASS 1 (LOGIC)

**Objective:** Verify logical correctness

**Review Checklist:**
- [ ] Are all edge cases handled? (null, empty, invalid input)
- [ ] Is error handling comprehensive?
- [ ] Are there any potential null reference exceptions?
- [ ] Does the logic match the acceptance criteria?
- [ ] Are database queries optimized?
- [ ] Are there any race conditions or concurrency issues?

**Action:** Fix any issues found immediately before proceeding

---

### PHASE 4 — SELF-REVIEW PASS 2 (STANDARDS)

**Objective:** Verify code quality and standards

**Review Checklist:**
- [ ] Do names follow the existing naming conventions?
- [ ] Is there any duplicated code that should be extracted?
- [ ] Are comments minimal and only where necessary?
- [ ] Are debug console.log/Console.WriteLine statements removed?
- [ ] Do files follow the project's organization patterns?
- [ ] Are imports/usings organized properly?

**Action:** Refactor and clean up as needed

---

### PHASE 5 — FINALIZATION

**Objective:** Document the changes for review

**Steps:**
1. Print a final summary to stdout in this exact format:
   
   ```
   # Work Item #{wi_id} — Implementation Summary
   
   ## What Was Implemented
   [Concise description of what was done]
   
   ## Files Modified
   - path/to/file1.cs — [what changed]
   - path/to/file2.ts — [what changed]
   
   ## Files Created
   - path/to/newfile.cs — [purpose]
   
   ## Tests Added
   - TestClassName.MethodName — [what it tests]
   
   ## Review Notes
   [Important points for the reviewer to know]
   ```

2. **DO NOT write any files** — output the summary to stdout only
3. **DO NOT commit or push** — the orchestrator handles git operations

**Deliverable:** Summary printed to stdout

---

## IMPORTANT REMINDERS

- Work autonomously — do not ask for confirmation
- Follow the phases in order — do not skip analysis
- Read before writing — understand existing patterns
- Test mentally — think through edge cases
- Document clearly — the summary is critical for review

**BEGIN PHASE 1 NOW**
"""
    
    return prompt


def _strip_html(html_text: str) -> str:
    """Basic HTML tag removal for cleaner prompts"""
    if not html_text:
        return ""
    
    # Simple regex-free approach for basic HTML stripping
    import re
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', html_text)
    # Decode common HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&amp;', '&')
    text = text.replace('&quot;', '"')
    # Clean up extra whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def _load_prompt_mapping() -> Dict[str, Any]:
    """
    Load prompt mapping configuration from prompt_mapping.json
    
    Returns:
        Mapping configuration dict with type_mappings and default_prompt
    """
    mapping_file = Path(__file__).parent / "prompt_mapping.json"
    
    if not mapping_file.exists():
        print(f"⚠️  Prompt mapping file not found: {mapping_file}")
        return {"type_mappings": {}, "default_prompt": None}
    
    try:
        with open(mapping_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except Exception as e:
        print(f"⚠️  Failed to load prompt mapping: {e}")
        return {"type_mappings": {}, "default_prompt": None}


def _get_prompt_path_for_work_item_type(work_item_type: str, repo_path: str) -> Optional[Path]:
    """
    Get prompt file path for a given work item type using the mapping configuration
    
    Args:
        work_item_type: Azure DevOps work item type (Bug, User Story, Task, etc.)
        repo_path: Repository path to resolve relative prompt paths
    
    Returns:
        Full path to prompt file or None if no mapping found
    """
    # Load mapping configuration
    mapping_config = _load_prompt_mapping()
    type_mappings = mapping_config.get("type_mappings", {})
    default_prompt = mapping_config.get("default_prompt")
    
    # Try exact match first (case-sensitive)
    if work_item_type in type_mappings:
        prompt_rel_path = type_mappings[work_item_type].get("prompt_file")
        if prompt_rel_path:
            prompt_path = Path(repo_path).parent / prompt_rel_path
            if prompt_path.exists():
                print(f"✅ Mapped '{work_item_type}' → {prompt_rel_path}")
                return prompt_path
    
    # Try case-insensitive match
    wi_type_lower = work_item_type.lower()
    for mapped_type, config in type_mappings.items():
        if mapped_type.lower() == wi_type_lower:
            prompt_rel_path = config.get("prompt_file")
            if prompt_rel_path:
                prompt_path = Path(repo_path).parent / prompt_rel_path
                if prompt_path.exists():
                    print(f"✅ Mapped '{work_item_type}' → {prompt_rel_path}")
                    return prompt_path
    
    # Try default prompt if configured
    if default_prompt:
        prompt_path = Path(repo_path).parent / default_prompt
        if prompt_path.exists():
            print(f"⚠️  No mapping for '{work_item_type}', using default: {default_prompt}")
            return prompt_path
    
    print(f"⚠️  No prompt mapping found for work item type '{work_item_type}'")
    return None


def _load_prompt_template(work_item_type: str, repo_path: str) -> Optional[str]:
    """
    Load prompt template based on work item type using mapping configuration
    
    Args:
        work_item_type: Type of work item
        repo_path: Path to repository (to resolve relative prompt paths)
    
    Returns:
        Prompt content or None if not found
    """
    # Get prompt path using the mapping configuration
    prompt_path = _get_prompt_path_for_work_item_type(work_item_type, repo_path)
    
    if not prompt_path:
        print(f"⚠️  No custom prompt configured for work item type '{work_item_type}', using default")
        return None
    
    try:
        content = prompt_path.read_text(encoding='utf-8')
        print(f"✅ Loaded custom prompt: {prompt_path.name}")
        return content
    except Exception as e:
        print(f"⚠️  Failed to load prompt {prompt_path}: {e}")
        return None


def _adapt_custom_prompt_for_autonomous(
    prompt_template: str,
    wi_id: int,
    title: str,
    description: str,
    acceptance_criteria: str,
    repo_path: str
) -> str:
    """
    Adapt a custom prompt template for autonomous (non-interactive) execution
    
    Removes:
    - User confirmation steps
    - Interactive wait points
    - MCP tool references (we use REST API instead)
    
    Adds:
    - Work item context
    - Autonomous execution instructions
    - Output file requirements
    
    Args:
        prompt_template: Original prompt content
        wi_id: Work item ID
        title: Work item title
        description: Work item description
        acceptance_criteria: Acceptance criteria
        repo_path: Repository path
    
    Returns:
        Adapted autonomous prompt
    """
    # Remove frontmatter (YAML between ---)
    prompt = re.sub(r'^---\n.*?\n---\n', '', prompt_template, flags=re.DOTALL | re.MULTILINE)
    
    # Remove interactive wait instructions
    interactive_patterns = [
        r'\*\*WAIT\*\* for .*?\n',
        r'- \*\*WAIT\*\* for .*?\n',
        r'Wait here and ask for the user to confirm.*?\n',
        r'Propose your understanding.*?to the user.*?\n',
        r'\*\*Ask Questions\*\*:.*?before proceeding.*?\n',
    ]
    
    for pattern in interactive_patterns:
        prompt = re.sub(pattern, '', prompt, flags=re.IGNORECASE)
    
    # Replace Phase 0 (MCP work item fetching) with direct context injection
    phase0_replacement = f"""## Phase 0: Work Item Context (Pre-loaded)

**Work Item Details:**
- **ID**: #{wi_id}
- **Title**: {title}
- **Repository**: {repo_path}

**Description:**
{description}

**Acceptance Criteria:**
{acceptance_criteria}

**Instructions**: You are executing in AUTONOMOUS mode. Proceed directly with the implementation without user confirmation. All work item details have been pre-loaded above.
"""
    
    # Replace the Phase 0 section
    prompt = re.sub(
        r'## Phase 0.*?(?=## Phase 1)',
        phase0_replacement,
        prompt,
        flags=re.DOTALL
    )
    
    # Add autonomous execution header with quality enforcement
    autonomous_header = f"""# AUTONOMOUS EXECUTION MODE — Work Item #{wi_id}

⚠️ **CRITICAL**: You are executing in fully autonomous mode. 
- Do NOT wait for user confirmation
- Do NOT ask questions
- Make reasonable assumptions and proceed
- Document all decisions in your implementation

---

"""
    
    # Add iterative quality loop instructions if enabled
    if is_enabled("quality_enforcement", "iterative_review"):
        max_iterations = is_enabled("quality_enforcement", "iterative_review", "max_iterations") or 3
        quality_loop = f"""
## 🔄 AUTONOMOUS QUALITY ENFORCEMENT (MANDATORY)

**THIS IS NON-NEGOTIABLE**: You MUST perform self-correction iterations until the code is production-ready.

### Self-Correction Loop Process:

After implementing your solution, you MUST:

1. **REVIEW YOUR OWN WORK** critically:
   - Re-read every file you modified
   - Check for logic errors, edge cases, null handling
   - Verify naming conventions match existing code
   - Confirm tests cover all scenarios
   - Look for code smells and potential bugs

2. **IF YOU FIND ANY ISSUES** (even minor ones):
   - **IMMEDIATELY FIX THEM** — do not just document them
   - Re-read the fixed code
   - Verify the fix doesn't introduce new issues
   
3. **REPEAT** review-fix cycle until you can honestly say:
   ✅ "This code is production-ready with no known issues"
   
**Maximum Iterations**: You have up to {max_iterations} correction passes. Use them all if needed.

**What triggers a correction iteration:**
- Logic errors or edge cases not handled
- Null reference potential
- Code not following existing patterns/conventions
- Missing error handling
- Incomplete test coverage
- Any issue you would catch in a PR review

**You CANNOT complete until:**
- All known issues are FIXED (not just noted)
- Code follows ALL existing conventions
- Tests are comprehensive
- You have high confidence in production-readiness

---

"""
        autonomous_header += quality_loop
    
    prompt = autonomous_header + prompt
    
    # Add output requirements at the end
    output_requirements = f"""

---

## AUTONOMOUS MODE OUTPUT REQUIREMENTS

**MANDATORY**: When implementation is complete, print a summary to stdout in this exact format:

```markdown
# Work Item #{wi_id} — Implementation Summary

## What Was Implemented
[Concise description]

## Files Modified
- path/to/file.ext — [what changed]

## Files Created
- path/to/file.ext — [purpose]

## Tests Added
- TestClass.TestMethod — [what it tests]
"""

    # Add quality enforcement requirements
    quality_requirements = []
    
    if is_enabled("quality_enforcement", "require_tests"):
        quality_requirements.append("""
### ✅ REQUIRED: Tests
- You MUST create or modify tests for your changes
- Tests must be listed in the summary
- No implementation is complete without tests""")
    
    if is_enabled("quality_enforcement", "require_documentation"):
        quality_requirements.append("""
### ✅ REQUIRED: Documentation
- All new public methods/classes must have documentation comments
- Complex logic must include inline comments explaining why (not what)
- Update README or technical docs if adding new features""")
    
    if is_enabled("quality_enforcement", "enforce_conventions"):
        quality_requirements.append("""
### ✅ REQUIRED: Follow Existing Conventions
- Naming must match existing patterns in the codebase
- File organization must follow project structure
- Code style must be identical to surrounding code
- If unsure, copy patterns from similar existing code""")
    
    if is_enabled("quality_enforcement", "iterative_review"):
        quality_requirements.append(f"""
### ✅ REQUIRED: Self-Correction Iterations
- Include a "Self-Review Iterations" section in summary
- Document each issue found and how you fixed it
- Confirm final code has no known issues""")
    
    if quality_requirements:
        output_requirements += "\n" + "\n".join(quality_requirements) + "\n"

    output_requirements += f"""

**Print this to stdout when done** (do NOT write to any file):
```markdown
# Work Item #{wi_id} — Implementation Summary

## What Was Implemented
[Concise description]

## Files Modified
- path/to/file.ext — [what changed]

## Files Created  
- path/to/file.ext — [purpose]

## Tests Added
- TestClass.TestMethod — [what it tests]
"""

    if is_enabled("quality_enforcement", "iterative_review"):
        output_requirements += f"""
## Self-Review Iterations
### Iteration 1
- **Issues Found**: [list issues]
- **Fixes Applied**: [what you fixed]

### Iteration 2 (if needed)
- **Issues Found**: [list issues or "None - code ready"]
- **Fixes Applied**: [what you fixed or "N/A"]

### Final Confidence
✅ Code is production-ready with no known issues
"""

    output_requirements += """
## Review Notes
[Important points for reviewer]
```

**DO NOT write any files** — print the summary to stdout only.
**DO NOT commit or push** — the orchestrator handles git operations automatically.
"""
    
    prompt = prompt + output_requirements
    
    return prompt
