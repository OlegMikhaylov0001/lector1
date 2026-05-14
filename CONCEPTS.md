# Deep Dive: Understanding Tool Use with Claude API

This document provides a deeper explanation of the concepts used in the agents. Read this to truly understand **how** and **why** the agent loop works.

## The Problem We're Solving

Traditional LLMs like Claude are very good at reasoning and generating text, but they can't:
- Get current information (like today's date)
- Read files from disk
- Make API calls
- Run calculations
- Access external systems

**Tool use** lets Claude safely request that we (the user's code) execute specific functions and return the results.

## How Tool Use Works: A Real Example

Let's trace through Agent 1 step-by-step:

### Step 0: Initial Setup
```python
# Define what tools Claude can request
TOOLS = [
    {
        "name": "get_date",
        "description": "Get the current date in ISO format",
        "input_schema": { ... }  # What parameters this tool accepts
    }
]

# Start with user's question
messages = [
    {"role": "user", "content": "What is the date difference between 2024-01-01 and today?"}
]
```

### Step 1: First Request to Claude
```python
response = client.messages.create(
    model="claude-haiku-4-5-20241022",
    max_tokens=1024,
    tools=TOOLS,  # Tell Claude what tools are available
    messages=messages
)
```

**What happens internally:**
- Claude sees the user's question
- Claude sees the `TOOLS` definition  
- Claude thinks: "I don't know today's date, but I have a tool that can get it!"
- Claude's response includes a **tool_use block** requesting the `get_date` tool
- `response.stop_reason == "tool_use"`

### Step 2: Claude Requests a Tool
```python
# response.content looks like:
[
    TextBlock(text="I'll help you calculate..."),
    ToolUseBlock(
        type="tool_use",
        id="toolu_01ABC123",
        name="get_date",
        input={}  # No input parameters needed for get_date
    )
]

# Check the stop reason
if response.stop_reason == "tool_use":
    # Find the tool_use blocks
    tool_uses = [block for block in response.content if block.type == "tool_use"]
    # tool_uses now has our ToolUseBlock
```

### Step 3: Execute the Tool
```python
# For each tool_use block Claude requested:
for tool_use in tool_uses:
    tool_name = tool_use.name  # "get_date"
    tool_input = tool_use.input  # {}
    
    # Execute our Python function
    tool_result = process_tool_call(tool_name, tool_input)
    # tool_result = "2025-05-14"
```

### Step 4: Return Results to Claude
**This is the critical part!** We must send back:

1. **Claude's own response** (so it knows what it requested)
2. **The tool result** (what the tool returned)

```python
# Add Claude's response to history
messages.append({"role": "assistant", "content": response.content})
# messages now has:
# [
#   {"role": "user", "content": "What is the date difference..."},
#   {"role": "assistant", "content": [TextBlock(...), ToolUseBlock(...)]}
# ]

# Add the tool result
messages.append({
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": "toolu_01ABC123",  # Must match the tool_use.id
            "content": "2025-05-14"
        }
    ]
})
# messages now has:
# [
#   {"role": "user", "content": "What is the date difference..."},
#   {"role": "assistant", "content": [...]},
#   {"role": "user", "content": [{"type": "tool_result", ...}]}
# ]
```

### Step 5: Continue the Loop
```python
# Send the ENTIRE updated conversation back to Claude
response = client.messages.create(
    model="claude-haiku-4-5-20241022",
    max_tokens=1024,
    tools=TOOLS,
    messages=messages  # Now includes tool_use request AND result
)
```

**What happens now:**
- Claude sees the full conversation including the tool result
- Claude can now see: "I asked for the date, and got 2025-05-14"
- Claude calculates: 2025-05-14 minus 2024-01-01 = 500 days
- Claude's response is text with the answer
- `response.stop_reason == "end_turn"` (Claude is done)

### Step 6: Extract Final Answer
```python
if response.stop_reason == "end_turn":
    # Claude is done. Get the text response
    text_blocks = [b for b in response.content if hasattr(b, "text")]
    final_answer = text_blocks[0].text
    # "The difference is 500 days"
    break  # Exit the loop
```

## Why Message History Matters

Look at what we're sending on each request:

**Request 1:**
```
messages = [
    {"role": "user", "content": "What is the date difference...?"}
]
```

**Request 2 (after tool execution):**
```
messages = [
    {"role": "user", "content": "What is the date difference...?"},
    {"role": "assistant", "content": [TextBlock(...), ToolUseBlock(...)]},
    {"role": "user", "content": [{"type": "tool_result", "content": "2025-05-14"}]}
]
```

Claude needs **both** pieces:
- The tool_use block (so it remembers what it requested)
- The tool_result (so it knows what the tool returned)

If we only sent the result without the tool_use block, Claude wouldn't understand what tool returned what. It's like someone telling you a phone number without you asking for it.

## Message Format: The Subtle Details

Notice the difference in how we add messages:

### When adding Claude's response:
```python
messages.append({
    "role": "assistant",
    "content": response.content  # Pass the entire content list
})
```

The `content` is the **entire list** of blocks (TextBlock, ToolUseBlock, etc.)

### When adding tool results:
```python
messages.append({
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": tool_use.id,  # Must match exactly
            "content": tool_result
        }
    ]
})
```

The `content` is a **list** containing a single tool_result object.

The `tool_use_id` MUST match the `tool_use.id` from Claude's response, or Claude won't know which result corresponds to which request.

## Understanding stop_reason

`response.stop_reason` tells us what happened:

| stop_reason | Meaning | Action |
|---|---|---|
| `"tool_use"` | Claude wants to use a tool | Execute the tool, add result to history, send back to Claude |
| `"end_turn"` | Claude has finished responding | Extract the text answer and exit the loop |
| `"max_tokens"` | Response hit max_tokens limit | You asked for too little tokens; increase max_tokens |
| `"stop_sequence"` | Hit a custom stop sequence | Advanced feature; usually not needed |

## Token Usage and Cost

Every API response includes token usage:

```python
response.usage.input_tokens   # Tokens we sent to Claude
response.usage.output_tokens  # Tokens Claude generated
```

For Claude Haiku 4.5 (cost per 1M tokens):
- Input: $0.80
- Output: $4.00

So if a request has 1000 input tokens and 100 output tokens:
```
Cost = (1000 * 0.80 + 100 * 4.00) / 1_000_000
Cost = (800 + 400) / 1_000_000 = $0.0012
```

This means each request costs about **0.1 cent** on average!

The agents track this per request and provide cost estimates.

## Why Tools Matter: The Limitations Without Them

Without tool use, Claude can't:

```python
# ❌ Get today's date
messages = [{"role": "user", "content": "What's today's date?"}]
response = client.messages.create(model=..., messages=messages)
# Claude: "I don't know, my knowledge was trained up to February 2025"

# ❌ Read a file
messages = [{"role": "user", "content": "Read important.txt"}]
# Claude: "I can't read files directly"

# ❌ Call external APIs
# Claude: "I can't make HTTP requests"
```

With tool use:

```python
# ✓ Get today's date
TOOLS = [{"name": "get_date", ...}]
# Claude: "I'll use get_date" → Tool returns "2025-05-14" → Claude answers

# ✓ Read a file
TOOLS = [{"name": "read_file", ...}]
# Claude: "I'll use read_file" → Tool returns contents → Claude answers

# ✓ Call external APIs
TOOLS = [{"name": "call_api", ...}]
# Claude: "I'll use call_api" → Tool makes request → Claude answers
```

## Multiple Tool Calls

Claude can request multiple tools in a single response:

```python
if response.stop_reason == "tool_use":
    tool_uses = [block for block in response.content if block.type == "tool_use"]
    
    # Might be multiple!
    for tool_use in tool_uses:  # Could loop multiple times
        # Execute each one and collect results
        tool_result = process_tool_call(tool_use.name, tool_use.input)
        
        # Add each result separately
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": tool_result
            }]
        })
```

Example: If Claude needs to read 3 files, it can request all 3 in one response. We execute all 3, then return all 3 results.

## Debugging Your Agents

### Issue: Claude keeps asking for the same tool

**Problem**: You're not appending the assistant response to history
```python
# ❌ Wrong
for tool_use in tool_uses:
    result = process_tool_call(...)
    messages.append({"role": "user", "content": [{"type": "tool_result", ...}]})
    # Never appended the assistant response!
```

**Solution**: Always append the full assistant response first
```python
# ✓ Correct
messages.append({"role": "assistant", "content": response.content})
for tool_use in tool_uses:
    result = process_tool_call(...)
    messages.append({"role": "user", "content": [{"type": "tool_result", ...}]})
```

### Issue: Tool not being called

**Problem**: Tool name doesn't match exactly (case-sensitive)
```python
# Tool defined as:
{"name": "read_file", ...}

# But Claude calls:
# "readFile" or "ReadFile"
```

**Solution**: Check the exact name matches and make descriptions clear

### Issue: Claude gives wrong answer

**Problem**: Tool executed, but result is incomplete
```python
# Tool returned:
"Project Report: Q1 2024\n\n[truncated]"

# Claude: "I don't see the revenue information"
```

**Solution**: Ensure your tool returns the complete information needed

## Best Practices

1. **Always append assistant response first**
   ```python
   messages.append({"role": "assistant", "content": response.content})
   # Then add tool results
   ```

2. **Tool IDs must match exactly**
   ```python
   tool_use_id = tool_use.id  # Must be exact
   ```

3. **Keep descriptions clear**
   ```python
   {
       "name": "read_file",
       "description": "Read the contents of a text file. Returns the entire file content."
   }
   ```

4. **Handle tool errors gracefully**
   ```python
   try:
       result = read_file("missing.txt")
   except FileNotFoundError:
       result = "Error: File not found"
   # Still return a result string
   ```

5. **Monitor tokens and costs**
   ```python
   total_cost = (input_tokens * 0.80 + output_tokens * 4.00) / 1_000_000
   ```

---

## Visual Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│ User: "What is the date difference between 2024-01-01 and today?"│
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
            ┌──────────────────────┐
            │ Create messages list: │
            │ [{"role": "user"...}]│
            └──────────────┬───────┘
                           │
                           ▼
                ┌───────────────────────┐
                │ Call client.messages  │
                │ .create() with TOOLS  │
                └───────────┬───────────┘
                            │
                            ▼
                 ┌──────────────────────┐
                 │ Claude analyzes...   │
                 │ "I need get_date"    │
                 └──────────┬───────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │ response.stop_reason == "tool_use"│
        └────────────┬──────────────────────┘
                     │
                     ▼
    ┌────────────────────────────────┐
    │ Extract tool_use blocks:       │
    │ name: "get_date"               │
    │ id: "toolu_01ABC123"           │
    └────────────┬───────────────────┘
                 │
                 ▼
    ┌────────────────────────────────┐
    │ Execute tool:                  │
    │ get_date_tool() → "2025-05-14" │
    └────────────┬───────────────────┘
                 │
                 ▼
    ┌────────────────────────────────┐
    │ Append to messages:            │
    │ 1. Assistant response          │
    │ 2. Tool result                 │
    └────────────┬───────────────────┘
                 │
                 ▼
    ┌────────────────────────────────┐
    │ Call client.messages.create()  │
    │ again with updated messages    │
    └────────────┬───────────────────┘
                 │
                 ▼
    ┌────────────────────────────────┐
    │ Claude sees the result and     │
    │ calculates: 2025-05-14 minus   │
    │ 2024-01-01 = 500 days          │
    └────────────┬───────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│ response.stop_reason == "end_turn"  │
└─────────────┬───────────────────────┘
              │
              ▼
 ┌────────────────────────────────┐
 │ Extract text from response     │
 │ "The difference is 500 days"   │
 └────────────┬───────────────────┘
              │
              ▼
 ┌────────────────────────────────┐
 │ Return final answer to user    │
 └────────────────────────────────┘
```

---

**Next Steps**: Run the agents, trace through this flow with the actual code, and modify them to add your own tools!
