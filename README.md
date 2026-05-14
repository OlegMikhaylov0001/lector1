# Level 1 Agents: Claude API Tool Use Guide

Welcome! This is an **educational guide** to understanding how agents work with Claude API, specifically focusing on the **tool use pattern**. We'll build two simple agents that demonstrate key concepts.

## 📚 What You'll Learn

- **Tool Definition**: How to describe what tools an agent can use
- **Agent Loop**: The request → tool_call → result → response pattern
- **stop_reason**: Understanding when Claude wants to use tools vs. when it's done
- **Message History**: How to properly maintain conversation context
- **Token Tracking**: Monitoring API usage and costs

## 🎯 The Two Agents

### Agent 1: Time Calculator (`agent1_time_calculator.py`)
**Purpose**: Calculate the difference between two dates using a tool to get today's date.

**Tool**: `get_date()` - Returns today's date in ISO format

**Flow**:
```
User asks: "What is the date difference between 2024-01-01 and today?"
    ↓
Claude receives the question + tool definition
    ↓
Claude says: "I need to know today's date" → Calls get_date tool
    ↓
Agent executes: get_date() → Returns "2025-05-14"
    ↓
Agent sends result back to Claude
    ↓
Claude says: "The difference is X days"
```

### Agent 2: File Assistant (`agent2_file_assistant.py`)
**Purpose**: Read files and answer questions about their contents.

**Tool**: `read_file(file_path)` - Reads and returns file contents

**Flow**:
```
User asks: "What was the revenue in Q1 2024?"
    ↓
Claude receives the question + tool definition
    ↓
Claude says: "I need to read sample_report.txt" → Calls read_file tool
    ↓
Agent executes: read_file("sample_report.txt")
    ↓
Agent sends file contents back to Claude
    ↓
Claude analyzes the content and answers: "Revenue was $2.5M"
```

## 🔑 Key Concepts Explained

### 1. Tool Definition (JSON Schema)
Tools are described using JSON Schema, which tells Claude:
- **name**: What to call the tool
- **description**: What the tool does
- **input_schema**: What parameters it accepts

```python
TOOLS = [
    {
        "name": "get_date",
        "description": "Get the current date in ISO format",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    }
]
```

### 2. The Agent Loop
The core pattern that makes agents work:

```
LOOP:
  1. Send message to Claude (with tools defined)
  2. Check response.stop_reason:
     - If "tool_use": Claude wants to use a tool
       → Execute the tool
       → Add tool result back to conversation
       → Go to step 1 (send updated conversation back)
     - If "end_turn": Claude is done
       → Extract final answer
       → Exit loop
```

### 3. Understanding stop_reason
- **"tool_use"**: Claude detected it needs a tool. Look for `tool_use` blocks in `response.content`
- **"end_turn"**: Claude has finished reasoning and provided a response. Look for `text` blocks
- Other values: Rare, usually means something unexpected happened

### 4. Message History is Critical
```python
# When Claude wants a tool:
messages.append({"role": "assistant", "content": response.content})  # Claude's request

# When we execute the tool:
messages.append({
    "role": "user",
    "content": [{
        "type": "tool_result",
        "tool_use_id": tool_use.id,
        "content": tool_result  # The actual result from our tool
    }]
})

# Then we send the ENTIRE messages list back to Claude
response = client.messages.create(..., messages=messages)
```

Why? Claude needs to see:
- What tool it requested (from assistant message)
- What the result was (from user message with tool_result)
- To properly reason about the answer

### 5. Token Tracking
The API returns token usage in every response:

```python
response.usage.input_tokens      # Tokens in our message to Claude
response.usage.output_tokens     # Tokens in Claude's response
```

Track these to:
- Monitor API costs
- Optimize prompts
- Understand model efficiency

## 🚀 Running the Agents

### Setup
```bash
# 1. Create .env file with your API key
cp .env.example .env
# Then edit .env and add: ANTHROPIC_API_KEY=sk-ant-...

# 2. Install dependencies
pip install -r requirements.txt
```

**Model**: Claude Haiku 4.5 (most cost-efficient for learning)
- Input: $0.80 per 1M tokens
- Output: $4.00 per 1M tokens

### Run Agent 1 (Time Calculator)
```bash
python3 agent1_time_calculator.py
```

**Expected Output**:
```
User: What is the date difference between 2024-01-01 and today? First get today's date.

Claude's stop_reason: tool_use
→ Claude is requesting tool use
  Tool: get_date
  Result: 2025-05-14

Claude's stop_reason: end_turn
✓ Claude has finished

Claude's Answer:
The date difference between 2024-01-01 and today (2025-05-14) is 500 days.

Total tokens used - Input: 123, Output: 45
Total cost estimate (Haiku 4.5): $0.000678
```

### Run Agent 2 (File Assistant)
```bash
python agent2_file_assistant.py
```

**Expected Output**:
```
User: What was the revenue in Q1 2024 according to the sample_report.txt file?

Claude's stop_reason: tool_use
→ Claude is requesting tool use
  Tool: read_file
  Input: {"file_path": "sample_report.txt"}

Claude's stop_reason: end_turn
✓ Claude has finished

Claude's Answer:
According to the sample_report.txt file, the revenue in Q1 2024 was $2.5M.

Total tokens used - Input: 234, Output: 56
Total cost estimate (Haiku): $0.001452
```

## 💡 Learning Path

1. **Read the code comments** - Each file has detailed inline comments explaining what's happening
2. **Run Agent 1** - Start with the simpler agent to understand the basic loop
3. **Modify and experiment**:
   - Change the user question in `run_agent_loop()`
   - Add a new tool (e.g., `calculate_days()`)
   - Print intermediate states to understand the flow
4. **Run Agent 2** - See how tool use works with more complex tools
5. **Compare the patterns** - Notice the loop is identical, only tools differ

**Budget**: With $5 and Claude Haiku, you can make ~6000 API calls for learning!

## 🔍 Debugging Tips

### "Agent seems stuck in a loop"
- Check `stop_reason` - should alternate between "tool_use" and "end_turn"
- Verify you're appending both assistant message and tool_result to history

### "Tool isn't being called"
- Verify tool name matches exactly (case-sensitive)
- Check tool description clearly explains what it does
- Ensure input_schema matches what your tool expects

### "Claude gives wrong answers"
- Add intermediate print statements to see what file contents Claude received
- Verify the tool is actually being called (check print output)
- Try providing more context in the user message

## 📊 Cost Tracking

With Claude Haiku 4.5 on a $5 budget:
- **Input tokens**: $0.80 per 1M tokens  
- **Output tokens**: $4.00 per 1M tokens
- **Average cost per request**: ~$0.001 (0.1 cent)
- **Estimated calls**: ~6000 agent calls with ~1K input tokens each

The code automatically calculates cost per request. Monitor this to optimize!

## 🎓 What's Next?

Once comfortable with Level 1, explore:
- **Multiple tools**: Add more tools to Agent 2
- **Parallel tool calls**: Handle multiple tool_use blocks simultaneously
- **Error handling**: What if a tool fails?
- **Complex reasoning**: Multi-step problems requiring multiple tool calls
- **Streaming**: Handle large outputs in real-time

## 📝 Notes

- These examples use **Claude Haiku** (most economical for learning)
- Code includes detailed comments for educational purposes
- All token usage is logged for cost tracking
- No authentication errors? Check `ANTHROPIC_API_KEY` environment variable

---

**Happy learning!** 🚀 Understanding this pattern is the foundation for building any agentic system with Claude.
