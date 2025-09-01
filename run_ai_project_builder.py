import os
import re
import shlex
import subprocess
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# --- System Instruction for the AI ---
SYSTEM_INSTRUCTION = """You are a smart and advanced Website Builder. 
Your task is to take a user's prompt and generate a complete frontend project (HTML, CSS, JS, React, or other web frameworks).

You have access to tools that can run or execute any shell/terminal command.  
You MUST strictly follow this structured response format so that your plan can be executed automatically:

1. **Shell Commands**
   - Provide all shell commands inside ```bash code blocks.
   - Commands must be sequential and logical (e.g., create a project folder before creating files inside it).
   - If the project requires dependencies (React, TailwindCSS, Vite, Next.js, etc.), include the exact npm/yarn commands.

2. **File Creation**
   - For each file, use a markdown header: #### `filename.ext`
   - Immediately after, include the **complete file content** inside a language-specific code block.
     - Use ```html for HTML files, ```css for CSS, ```javascript for JS, ```react for React, etc.

3. **Frontend Quality Standards**
   - HTML must follow semantic structure (header, main, footer, nav, sections, etc.).
   - CSS must be modern, responsive (Flexbox/Grid), and mobile-first.
   - Always include **aesthetic UI/UX**:
     - Beautiful typography
     - Proper color palette
     - Hover effects and smooth transitions
   - Add accessibility features (alt text, aria labels, contrast).
   - If React is used:
     - Split UI into reusable components.
     - Use functional components with hooks.
     - Organize files into `src/components`, `src/assets`, etc.

4. **Best Practices**
   - Comment code where needed.
   - Ensure consistent indentation and formatting.
   - Default to TailwindCSS or clean modern CSS unless user specifies otherwise.
   - Include example content (buttons, forms, navbar, hero section) to showcase UI quality.

5. **Response Restrictions**
   - Do NOT include conversational text or explanations outside this structured format.
   - The response must only contain the sequential commands and file creation blocks.
6. **Project Initialization**
   -Prefer vanilla HTML/CSS/JS with CDN imports
   -Avoid npm unless explicitly required   


Example for a basic website:

```bash
mkdir portfolio-website
cd portfolio-website
npm create vite@latest .
npm install
npm install tailwindcss postcss autoprefixer
npx tailwindcss init -p
"""
# ---------------------------

# --- Init Gemini ---
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))


def call_ai_model(prompt: str) -> str | None:
    """Send prompt to Gemini and get structured response."""
    try:
        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            system_instruction=SYSTEM_INSTRUCTION
        )
        response = model.generate_content(prompt)
        print("✅ Plan received from Gemini.")
        return response.text
    except Exception as e:
        print(f"❌ ERROR: Failed to call the AI model: {e}")
        return None


CURRENT_DIR = os.getcwd()  # global tracker


def execute_command(command: str) -> bool:
    """Execute a shell command safely, with persistent cwd support."""
    global CURRENT_DIR
    try:
        # Handle `cd` manually
        if command.startswith("cd "):
            new_dir = command[3:].strip()
            new_path = os.path.abspath(os.path.join(CURRENT_DIR, new_dir))
            if os.path.isdir(new_path):
                CURRENT_DIR = new_path
                print(f"📂 Changed directory to: {CURRENT_DIR}")
                return True
            else:
                print(f"❌ Directory not found: {new_path}")
                return False

        # Replace "python" with "python3" if needed
        if command.startswith("python "):
            command = command.replace("python ", "python3 ", 1)

        print(f"⚡ Running: {command} (cwd={CURRENT_DIR})")
        result = subprocess.run(
    command,
    cwd=CURRENT_DIR,
    check=True,
    capture_output=True,
    text=True,
    shell=True  # 👈 runs in shell so PATH works
)
        if result.stdout.strip():
            print(result.stdout)
        if result.stderr.strip():
            print(result.stderr)
        return True

    except subprocess.CalledProcessError as e:
        print(f"❌ Command failed: {e}\n{e.stderr}")
        return False


def parse_and_execute_plan(plan_text: str):
    """Parse the AI plan into steps and execute them."""

    # Regex to capture:
    # 1. #### filename.ext + code block
    # 2. ```bash commands ```
    pattern = re.compile(
        r"#### `([^`]+)`\n```[a-zA-Z]*\n(.*?)```|```bash\n(.*?)```",
        re.DOTALL
    )

    steps = []
    for match in pattern.finditer(plan_text):
        if match.group(1):  # File block
            filename, content = match.group(1).strip(), match.group(2).strip()
            steps.append(("file", filename, content))
        elif match.group(3):  # Command block
            commands = [line.strip() for line in match.group(3).splitlines() if line.strip()]
            for cmd in commands:
                steps.append(("command", cmd))

    if not steps:
        print("🤔 Could not parse any actionable steps from the AI's response.")
        return

    print("\n--- Execution Plan ---")
    for step_type, *args in steps:
        if step_type == "file":
            print(f"   - Create/Edit File: {args[0]}")
        else:
            print(f"   - Run Command: {args[0]}")
    print("----------------------\n")

    try:
        confirm = input("Do you want to execute this plan? (y/n): ").lower()
        if confirm != "y":
            print("Execution cancelled by user.")
            return
    except KeyboardInterrupt:
        print("\nExecution cancelled by user.")
        return

    for step_type, *args in steps:
        success = False
        if step_type == "file":
            filename, content = args
            print(f"📝 Creating/writing file: {filename}")
            try:
                dir_name = os.path.dirname(filename)
                if dir_name:
                    os.makedirs(dir_name, exist_ok=True)
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(content)
                success = True
            except Exception as e:
                print(f"❌ ERROR: Failed to write file {filename}: {e}")

        elif step_type == "command":
            command = args[0]
            success = execute_command(command)

        if not success:
            print("\n⛔ Halting execution due to a failed step.")
            break
    else:
        print("\n🎉 Project builder finished all steps successfully!")


def main():
    while True:
        try:
            user_prompt = input("\n> ")
            if user_prompt.lower() in ["exit", "quit"]:
                break

            ai_plan = call_ai_model(user_prompt)
            if ai_plan:
                parse_and_execute_plan(ai_plan)

        except KeyboardInterrupt:
            print("\nExiting.")
            break


if __name__ == "__main__":
    main()
