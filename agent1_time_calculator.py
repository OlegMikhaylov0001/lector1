"""
AGENT 1: Time Calculator
========================

Educational guide demonstrating Claude API tool use for calculating days between dates.

Key Concepts:
- Tool definition using tool_choice parameter
- The agent loop: request → tool_call detection → execute tool → send result back
- Understanding stop_reason ("tool_use" vs "end_turn")
- Proper message history management
- Token usage tracking with Claude model

This agent uses a single tool (get_date) that returns today's date in ISO format.
The agent then uses this to calculate the time difference between two dates.
"""

from anthropic import Anthropic
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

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
# Tools are specified in JSON Schema format and describe what the model can do
TOOLS = [
    {
        "name": "get_date",
        "description": "Get the current date in ISO format (YYYY-MM-DD)",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    }
]


def get_date_tool() -> str:
    """
    Tool implementation: Returns today's date in ISO format.
    This is the actual Python function that executes when the model calls the tool.
    """
    return datetime.now().strftime("%Y-%m-%d")


def process_tool_call(tool_name: str, tool_input: dict) -> str:
    """
    Execute the requested tool and return the result.

    Args:
        tool_name: Name of the tool to execute
        tool_input: Input parameters for the tool

    Returns:
        String result from the tool execution
    """
    if tool_name == "get_date":
        return get_date_tool()
    else:
        return f"Unknown tool: {tool_name}"


def run_agent_loop(user_question: str) -> tuple:
    """
    Main agent loop demonstrating the tool use pattern.

    Args:
        user_question: The question from the user

    Returns:
        Tuple of (input_tokens, output_tokens) for the entire interaction

    The loop works as follows:
    1. Send a message to Claude with tools defined
    2. Claude responds - either with text or by requesting tool use
    3. If Claude wants to use a tool (stop_reason == "tool_use"), execute it
    4. Add Claude's response AND the tool result back to the conversation
    5. Send the updated conversation back to Claude
    6. Repeat until stop_reason == "end_turn" (Claude is done)
    """

    # Initialize conversation history
    # This is crucial: we must maintain the ENTIRE conversation history
    # including Claude's requests for tool use and our tool results
    messages = [
        {
            "role": "user",
            "content": user_question
        }
    ]

    print(f"\nUser: {user_question}\n")

    total_input_tokens = 0
    total_output_tokens = 0

    # Agent loop - continues until Claude is done (stop_reason == "end_turn")
    while True:
        print("-" * 70)

        # Step 1: Call Claude API with tools defined
        # Important: tools are specified at the top level of the request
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

        # Step 2: Check the stop_reason
        # "tool_use" means Claude wants to call a tool
        # "end_turn" means Claude is done and has provided a final answer
        if response.stop_reason == "tool_use":
            print("\n→ Claude is requesting tool use")

            # Step 3: Process tool calls
            # Claude's response can contain multiple content blocks
            # Some are text, some are tool_use blocks
            tool_uses = [block for block in response.content if block.type == "tool_use"]

            for tool_use in tool_uses:
                print(f"  Tool: {tool_use.name}")
                print(f"  Input: {json.dumps(tool_use.input, indent=2)}")

                # Execute the tool
                tool_result = process_tool_call(tool_use.name, tool_use.input)
                print(f"  Result: {tool_result}")

                # CRITICAL: Add Claude's response (including tool_use block) to history
                # This is how Claude knows what it requested
                messages.append({"role": "assistant", "content": response.content})

                # CRITICAL: Add the tool result back to the conversation
                # The model needs to see what the tool returned to continue reasoning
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
            # Unexpected stop reason
            print(f"Unexpected stop_reason: {response.stop_reason}")
            break

    print(f"\nTokens: input={total_input_tokens}, output={total_output_tokens} | Cost: ${(total_input_tokens * 0.80 + total_output_tokens * 4.00) / 1_000_000:.6f}\n")

    return total_input_tokens, total_output_tokens


def main():
    """Interactive main loop for the Time Calculator agent."""
    total_input_tokens = 0
    total_output_tokens = 0
    total_cost = 0.0

    print("\n" + "="*70)
    print("AGENT 1: Time Calculator - Interactive Mode")
    print("="*70)
    print("Введите вопрос о датах (или 'выход'/'exit' для завершения)")
    print("Примеры: 'Сколько дней от 2023-01-01 до сегодня?'")
    print("         'Какая сегодня дата?'")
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
