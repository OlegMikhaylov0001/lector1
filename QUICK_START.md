# Quick Start Guide

Get the agents running in 2 minutes.

## 1. Create .env File

Copy `.env.example` и добавьте ваш API ключ:

```bash
# Copy the template
cp .env.example .env

# Edit .env and add your API key
# ANTHROPIC_API_KEY=sk-ant-...
```

Или создайте .env файл вручную:

```bash
echo "ANTHROPIC_API_KEY=sk-ant-ваш-ключ" > .env
```

Get your key from: [console.anthropic.com/account/keys](https://console.anthropic.com/account/keys)

**Важно:** `.env` файл в `.gitignore` и не будет загружен в Git!

## 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Or with python3 explicitly:
```bash
python3 -m pip install -r requirements.txt
```

## 3. Run the Agents

### Quick test (both agents):
```bash
bash setup_and_run.sh
```

### Or run individually:

**Agent 1 - Time Calculator:**
```bash
python3 agent1_time_calculator.py
```

**Agent 2 - File Assistant:**
```bash
python3 agent2_file_assistant.py
```

## What You'll See

Both agents will output:
```
Claude's stop_reason: tool_use
→ Claude is requesting tool use
  Tool: [tool name]
  
[tool executes]

Claude's stop_reason: end_turn
✓ Claude has finished

Claude's Answer:
[Final response from Claude]

Total tokens used - Input: X, Output: Y
Total cost estimate (Haiku): $Z
```

## Troubleshooting

### "ANTHROPIC_API_KEY not found in .env file"
- Создайте .env файл с вашим ключом
- Run: `cp .env.example .env`
- Edit .env и добавьте ваш ключ: `ANTHROPIC_API_KEY=sk-ant-...`
- Verify: `cat .env` (should show your key)

### "ModuleNotFoundError: No module named 'anthropic'"
- Dependencies aren't installed
- Run: `pip install -r requirements.txt`

### "FileNotFoundError: sample_report.txt"
- Only happens with Agent 2
- It auto-creates the file, but if it fails:
- Run: `python3 -c "from agent2_file_assistant import create_sample_file; create_sample_file()"`

### Agent seems stuck
- Press Ctrl+C to stop
- Check your API key is valid
- Check you have credit on your account

## Understanding the Output

Each run shows:

| Output | Meaning |
|--------|---------|
| `stop_reason: tool_use` | Claude is requesting a tool |
| `Tool: get_date` | Name of the tool Claude wants |
| `stop_reason: end_turn` | Claude finished and has an answer |
| `Total cost: $0.00X` | How much this request cost |

## Model Used

Используется **Claude Haiku 4.5** — самая экономичная модель:
- Input: $0.80 per 1M tokens
- Output: $4.00 per 1M tokens
- Идеально для обучения и экспериментов

С бюджетом $5 можете сделать ~6000 запросов!

Если нужна другая модель, измените `model="claude-haiku-4-5-20241022"` в обоих агентах на нужную вам.

## Modifying the Agents

### Change Agent 1's Question
Edit `agent1_time_calculator.py`, line ~166:
```python
run_agent_loop("Your new question here")
```

### Change Agent 2's Questions
Edit `agent2_file_assistant.py`, line ~183-184:
```python
run_agent_loop("Your question here?")
```

### Add a New Tool
1. Define it in `TOOLS` list (JSON Schema)
2. Create the function (e.g., `my_tool(params)`)
3. Add to `process_tool_call()` function
4. Reference in agent loop

Example - add a calculator tool:
```python
# Add to TOOLS
{
    "name": "calculate",
    "description": "Perform a calculation",
    "input_schema": {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Math expression like '2+2' or '10*5'"
            }
        },
        "required": ["expression"]
    }
}

# Add the function
def calculate_tool(expression: str) -> str:
    try:
        return str(eval(expression))
    except:
        return "Invalid expression"

# Update process_tool_call()
def process_tool_call(tool_name: str, tool_input: dict) -> str:
    if tool_name == "get_date":
        return get_date_tool()
    elif tool_name == "calculate":
        return calculate_tool(tool_input.get("expression", ""))
    # ...
```

## Next Steps

1. **Run the agents** - Get them working first
2. **Read CONCEPTS.md** - Understand how tool use works
3. **Modify Agent 1** - Change the question, add a tool
4. **Modify Agent 2** - Ask different questions, read different files
5. **Build your own agent** - Create Agent 3 with your tools!

## Cost Tracking

With Claude Haiku:
- Input: $0.80 per 1M tokens
- Output: $4.00 per 1M tokens

The agents show cost per request. With $5:
- ~6,250 requests with 1K tokens input each
- Perfect for learning!

---

**Ready?** Run `bash setup_and_run.sh` and watch Claude use tools! 🚀
