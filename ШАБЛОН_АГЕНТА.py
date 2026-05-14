"""
ШАБЛОН ДЛЯ СОЗДАНИЯ НОВОГО АГЕНТА

Инструкции:
1. Скопируйте этот файл
2. Замените:
   - NAME (имя агента)
   - DESCRIPTION (описание)
   - TOOLS (инструменты)
   - Функции инструментов
3. Используйте в качестве основы для нового агента

Пример использования:
   cp ШАБЛОН_АГЕНТА.py agent3_my_new_agent.py
   # Отредактируйте agent3_my_new_agent.py
   python3 agent3_my_new_agent.py
"""

from anthropic import Anthropic
import json
import os
from pathlib import Path

# ═══════════════════════════════════════════════════════════════
# КОНФИГУРАЦИЯ АГЕНТА - ЗАМЕНИТЕ ЭТИ ЗНАЧЕНИЯ
# ═══════════════════════════════════════════════════════════════

AGENT_NAME = "Agent Template"  # ← ИЗМЕНИТЕ ИМЯ
AGENT_DESCRIPTION = """
Agent for [ваше описание здесь]

Инструменты:
- tool1: [описание]
- tool2: [описание]
"""

# ═══════════════════════════════════════════════════════════════
# ИНСТРУМЕНТЫ (TOOLS)
# ═══════════════════════════════════════════════════════════════

TOOLS = [
    # ПРИМЕР 1:
    {
        "name": "tool1",
        "description": "Description of what this tool does",
        "input_schema": {
            "type": "object",
            "properties": {
                "param1": {
                    "type": "string",
                    "description": "Parameter description"
                }
            },
            "required": ["param1"],
        },
    },
    # ПРИМЕР 2:
    {
        "name": "tool2",
        "description": "Another tool description",
        "input_schema": {
            "type": "object",
            "properties": {
                "param1": {
                    "type": "string",
                    "description": "First parameter"
                },
                "param2": {
                    "type": "integer",
                    "description": "Optional parameter"
                }
            },
            "required": ["param1"],
        },
    },
]

# ═══════════════════════════════════════════════════════════════
# ФУНКЦИИ ИНСТРУМЕНТОВ
# ═══════════════════════════════════════════════════════════════

def tool1_impl(param1: str) -> str:
    """
    Реализация первого инструмента.

    Args:
        param1: Описание параметра

    Returns:
        Результат инструмента как строка
    """
    try:
        # ← НАПИШИТЕ ЛОГИКУ ИНСТРУМЕНТА ЗДЕСЬ
        result = f"Tool1 called with: {param1}"
        return result
    except Exception as e:
        return f"Error in tool1: {str(e)}"


def tool2_impl(param1: str, param2: int = None) -> str:
    """
    Реализация второго инструмента.

    Args:
        param1: Первый параметр
        param2: Опциональный параметр

    Returns:
        Результат инструмента как строка
    """
    try:
        # ← НАПИШИТЕ ЛОГИКУ ИНСТРУМЕНТА ЗДЕСЬ
        result = f"Tool2 called with: param1={param1}, param2={param2}"
        return result
    except Exception as e:
        return f"Error in tool2: {str(e)}"


# ═══════════════════════════════════════════════════════════════
# ОБРАБОТЧИК ИНСТРУМЕНТОВ
# ═══════════════════════════════════════════════════════════════

def process_tool_call(tool_name: str, tool_input: dict) -> str:
    """
    Выполняет запрошенный инструмент.

    Args:
        tool_name: Имя инструмента
        tool_input: Параметры инструмента

    Returns:
        Результат выполнения
    """
    if tool_name == "tool1":
        return tool1_impl(tool_input.get("param1", ""))
    elif tool_name == "tool2":
        return tool2_impl(
            tool_input.get("param1", ""),
            tool_input.get("param2")
        )
    else:
        return f"Unknown tool: {tool_name}"


# ═══════════════════════════════════════════════════════════════
# ОСНОВНОЙ ЦИКЛ АГЕНТА
# ═══════════════════════════════════════════════════════════════

def run_agent_loop(user_question: str) -> tuple:
    """
    Основной цикл работы агента.

    Args:
        user_question: Вопрос пользователя

    Returns:
        Кортеж (input_tokens, output_tokens)
    """
    # Инициализация API клиента
    env_path = Path(__file__).parent / ".env"
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key and env_path.exists():
        with open(env_path) as f:
            for line in f:
                if line.startswith("ANTHROPIC_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()
                    break

    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not found")

    client = Anthropic(api_key=api_key)

    # Инициализация истории сообщений
    messages = [{"role": "user", "content": user_question}]

    print(f"\nUser: {user_question}\n")

    total_input_tokens = 0
    total_output_tokens = 0

    # Цикл взаимодействия с Claude
    while True:
        print("-" * 70)

        # Запрос к Claude
        response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=1024,
            tools=TOOLS,
            messages=messages
        )

        # Отслеживание токенов
        total_input_tokens += response.usage.input_tokens
        total_output_tokens += response.usage.output_tokens

        print(f"\nClaude's stop_reason: {response.stop_reason}")
        print(f"Tokens this turn: input={response.usage.input_tokens}, output={response.usage.output_tokens}")

        # Проверка stop_reason
        if response.stop_reason == "tool_use":
            print("\n→ Claude is requesting tool use")

            # Обработка инструментов
            tool_uses = [block for block in response.content if block.type == "tool_use"]

            for tool_use in tool_uses:
                print(f"  Tool: {tool_use.name}")
                print(f"  Input: {json.dumps(tool_use.input, indent=2)}")

                # Выполнение инструмента
                tool_result = process_tool_call(tool_use.name, tool_use.input)
                display_result = tool_result[:200] + "..." if len(tool_result) > 200 else tool_result
                print(f"  Result: {display_result}")

                # Добавление ответа Claude в историю
                messages.append({"role": "assistant", "content": response.content})

                # Добавление результата инструмента в историю
                messages.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": tool_result
                    }]
                })

        elif response.stop_reason == "end_turn":
            print("\n✓ Claude has finished (stop_reason: end_turn)")

            # Извлечение ответа
            text_content = [block for block in response.content if hasattr(block, "text")]
            if text_content:
                print(f"\nClaude's Answer:\n{text_content[0].text}")

            break

        else:
            print(f"Unexpected stop_reason: {response.stop_reason}")
            break

    print(f"\nTokens: input={total_input_tokens}, output={total_output_tokens} | Cost: ${(total_input_tokens * 0.80 + total_output_tokens * 4.00) / 1_000_000:.6f}\n")

    return total_input_tokens, total_output_tokens


# ═══════════════════════════════════════════════════════════════
# ИНТЕРАКТИВНЫЙ РЕЖИМ
# ═══════════════════════════════════════════════════════════════

def main():
    """Интерактивный основной цикл агента."""
    total_input_tokens = 0
    total_output_tokens = 0
    total_cost = 0.0

    print("\n" + "="*70)
    print(f"{AGENT_NAME} - Interactive Mode")
    print("="*70)
    print("Введите вопрос (или 'выход'/'exit' для завершения)")
    print("="*70 + "\n")

    while True:
        user_input = input("Ваш вопрос: ").strip()

        # Проверка команд выхода
        if user_input.lower() in ["выход", "exit", "quit", "q"]:
            break

        # Пропуск пустого ввода
        if not user_input:
            print("Пожалуйста, введите вопрос.\n")
            continue

        # Запуск агента
        try:
            input_tokens, output_tokens = run_agent_loop(user_input)

            # Накопление статистики
            total_input_tokens += input_tokens
            total_output_tokens += output_tokens
            total_cost += (input_tokens * 0.80 + output_tokens * 4.00) / 1_000_000

            print("-" * 70 + "\n")

        except Exception as e:
            print(f"❌ Ошибка: {e}\n")
            print("-" * 70 + "\n")

    # Итоговая статистика
    print("\n" + "="*70)
    print("Session Summary:")
    print(f"Total Input Tokens: {total_input_tokens}")
    print(f"Total Output Tokens: {total_output_tokens}")
    print(f"Total Cost: ${total_cost:.6f}")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
