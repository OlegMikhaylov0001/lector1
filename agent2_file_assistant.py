"""
AGENT 2: File Assistant
=======================

Educational guide demonstrating Claude API tool use for reading files and answering questions.

Key Concepts:
- Multiple tools (read_file)
- Tool with input parameters and validation
- Dynamic tool use based on user questions
- Conversation history with tool results
- Token tracking and cost estimation

This agent uses a read_file tool that allows the model to read file contents.
The user asks questions about the file, and the agent reads the file if needed
before answering the question.
"""

from anthropic import Anthropic
import json
import os
from pathlib import Path
import pdfplumber

# Load environment variables from .env file
# Find .env in the same directory as this script
env_path = Path(__file__).parent / ".env"

# Try to get API key from environment variable first
api_key = os.getenv("ANTHROPIC_API_KEY")

# If not found, try reading from .env file
if not api_key and env_path.exists():
    try:
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("ANTHROPIC_API_KEY="):
                    api_key = line.split("=", 1)[1]
                    break
    except Exception as e:
        print(f"Warning: Could not read .env file: {e}")

if not api_key:
    raise ValueError(
        "ANTHROPIC_API_KEY not found. "
        "Please set ANTHROPIC_API_KEY environment variable or create .env file"
    )

client = Anthropic(api_key=api_key)

# Define the tools that our agent can use
TOOLS = [
    {
        "name": "read_file",
        "description": "Read the contents of a text file (TXT, CSV, JSON, etc.)",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the file to read (relative to current directory)"
                }
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "read_pdf",
        "description": "Read and extract text from a PDF file",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the PDF file to read (relative to current directory)"
                },
                "max_pages": {
                    "type": "integer",
                    "description": "Maximum number of pages to read (optional, default: all pages)"
                }
            },
            "required": ["file_path"],
        },
    }
]


def read_file_tool(file_path: str) -> str:
    """
    Tool implementation: Read and return file contents.

    Args:
        file_path: Path to the file to read

    Returns:
        File contents as a string, or error message if file doesn't exist
    """
    try:
        if not os.path.exists(file_path):
            return f"Error: File '{file_path}' not found"

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        return content
    except Exception as e:
        return f"Error reading file: {str(e)}"


def read_pdf_tool(file_path: str, max_pages: int = None) -> str:
    """
    Tool implementation: Read and extract text from a PDF file.

    Args:
        file_path: Path to the PDF file
        max_pages: Maximum number of pages to read (optional)

    Returns:
        Extracted text from PDF, or error message if file doesn't exist
    """
    try:
        if not os.path.exists(file_path):
            return f"Error: PDF file '{file_path}' not found"

        if not file_path.lower().endswith('.pdf'):
            return f"Error: File '{file_path}' is not a PDF file"

        text = ""
        with pdfplumber.open(file_path) as pdf:
            # Determine how many pages to read
            pages_to_read = len(pdf.pages)
            if max_pages and max_pages > 0:
                pages_to_read = min(max_pages, len(pdf.pages))

            text += f"PDF: {file_path}\n"
            text += f"Total pages: {len(pdf.pages)}\n"
            text += f"Reading pages: 1 to {pages_to_read}\n"
            text += "=" * 50 + "\n\n"

            # Extract text from each page
            for i, page in enumerate(pdf.pages[:pages_to_read]):
                text += f"--- Page {i + 1} ---\n"
                page_text = page.extract_text()
                if page_text:
                    text += page_text
                else:
                    text += "[No text extracted from this page]\n"
                text += "\n\n"

        return text

    except Exception as e:
        return f"Error reading PDF: {str(e)}"


def process_tool_call(tool_name: str, tool_input: dict) -> str:
    """
    Execute the requested tool and return the result.

    Args:
        tool_name: Name of the tool to execute
        tool_input: Input parameters for the tool

    Returns:
        String result from the tool execution
    """
    if tool_name == "read_file":
        return read_file_tool(tool_input.get("file_path", ""))
    elif tool_name == "read_pdf":
        max_pages = tool_input.get("max_pages")
        return read_pdf_tool(tool_input.get("file_path", ""), max_pages)
    else:
        return f"Unknown tool: {tool_name}"


def run_agent_loop(user_message: str) -> tuple:
    """
    Main agent loop demonstrating tool use for file operations.

    Args:
        user_message: The user's question about the file

    Returns:
        Tuple of (input_tokens, output_tokens) for the entire interaction

    The pattern is the same as Agent 1:
    1. Send user message to Claude with tools defined
    2. Claude may request tool use (read_file)
    3. Execute the tool and send results back
    4. Claude continues reasoning with the file contents
    5. Return final answer when stop_reason == "end_turn"
    """

    # Initialize conversation history with the user's question
    messages = [
        {
            "role": "user",
            "content": user_message
        }
    ]

    print(f"\nUser: {user_message}\n")

    total_input_tokens = 0
    total_output_tokens = 0

    # Agent loop
    while True:
        print("-" * 70)

        # Call Claude API with tools defined
        # MODEL: Claude Haiku 4.5 - экономичная модель для обучения
        response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=1024,
            tools=TOOLS,
            messages=messages
        )

        # Track token usage
        total_input_tokens += response.usage.input_tokens
        total_output_tokens += response.usage.output_tokens

        print(f"\nClaude's stop_reason: {response.stop_reason}")
        print(f"Tokens this turn: input={response.usage.input_tokens}, output={response.usage.output_tokens}")

        # Check if Claude wants to use tools
        if response.stop_reason == "tool_use":
            print("\n→ Claude is requesting tool use")

            # Find all tool_use blocks in the response
            tool_uses = [block for block in response.content if block.type == "tool_use"]

            for tool_use in tool_uses:
                print(f"  Tool: {tool_use.name}")
                print(f"  Input: {json.dumps(tool_use.input, indent=2)}")

                # Execute the tool
                tool_result = process_tool_call(tool_use.name, tool_use.input)

                # Truncate long results for display
                display_result = tool_result[:200] + "..." if len(tool_result) > 200 else tool_result
                print(f"  Result: {display_result}")

                # Add Claude's response to history
                # This includes the tool_use block so Claude knows what it requested
                messages.append({"role": "assistant", "content": response.content})

                # Add the tool result back to the conversation
                # This is how Claude receives the tool output to continue reasoning
                messages.append({
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_use.id,
                            "content": tool_result
                        }
                    ]
                })

        elif response.stop_reason == "end_turn":
            print("\n✓ Claude has finished (stop_reason: end_turn)")

            # Extract and display the final response
            text_content = [block for block in response.content if hasattr(block, "text")]
            if text_content:
                print(f"\nClaude's Answer:\n{text_content[0].text}")

            break

        else:
            print(f"Unexpected stop_reason: {response.stop_reason}")
            break

    print(f"\nTokens: input={total_input_tokens}, output={total_output_tokens} | Cost: ${(total_input_tokens * 0.80 + total_output_tokens * 4.00) / 1_000_000:.6f}\n")

    return total_input_tokens, total_output_tokens


def create_sample_file():
    """Create a sample file for the agent to read."""
    sample_content = """Project Report: Q1 2024 Performance

Executive Summary:
The Q1 2024 period showed strong performance across all key metrics.
Revenue increased by 15% compared to Q4 2023.

Financial Highlights:
- Total Revenue: $2.5M
- Operating Expenses: $1.2M
- Net Profit: $1.3M
- Profit Margin: 52%

Key Achievements:
1. Launched 3 new product features
2. Expanded to 2 new markets (EU and APAC)
3. Increased customer retention to 94%
4. Reduced support tickets by 20% through automation

Team Growth:
- Engineering: +5 hires
- Sales: +3 hires
- Marketing: +2 hires
- Total headcount: 42 employees

Looking Forward:
Q2 priorities include scaling operations and improving product performance.
"""

    with open("sample_report.txt", "w") as f:
        f.write(sample_content)

    print("Created sample_report.txt")


def main():
    """Interactive main loop for the File Assistant agent."""
    # Create sample file once at the beginning
    create_sample_file()

    total_input_tokens = 0
    total_output_tokens = 0
    total_cost = 0.0

    print("\n" + "="*70)
    print("AGENT 2: File Assistant - Interactive Mode")
    print("="*70)
    print("Введите вопрос о файлах (или 'выход'/'exit' для завершения)")
    print("Примеры: 'Какой доход в Q1 2024 по sample_report.txt?'")
    print("         'Проанализируй fake_events_q1_2023.csv'")
    print("         'Прочитай файл.txt и расскажи...'")
    print("="*70 + "\n")

    while True:
        user_input = input("Ваш вопрос: ").strip()

        # Check for exit commands
        if user_input.lower() in ["выход", "exit", "quit", "q"]:
            break

        # Skip empty input
        if not user_input:
            print("Пожалуйста, введите вопрос.\n")
            continue

        # Run the agent
        try:
            input_tokens, output_tokens = run_agent_loop(user_input)

            # Accumulate statistics
            total_input_tokens += input_tokens
            total_output_tokens += output_tokens
            total_cost += (input_tokens * 0.80 + output_tokens * 4.00) / 1_000_000

            print("-" * 70 + "\n")

        except Exception as e:
            print(f"❌ Ошибка: {e}\n")
            print("-" * 70 + "\n")

    # Show session summary
    print("\n" + "="*70)
    print("Session Summary:")
    print(f"Total Input Tokens: {total_input_tokens}")
    print(f"Total Output Tokens: {total_output_tokens}")
    print(f"Total Cost: ${total_cost:.6f}")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
