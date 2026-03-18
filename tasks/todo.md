# Conversational Ideation CLI Tool — Implementation Plan

## Overview

A conversational CLI tool that uses the Claude API (claude-sonnet-4-6) to assist with
brainstorming, idea expansion, and exploration through iterative back-and-forth dialogue.
Built in Python, following the patterns established in this repository's existing scripts.

---

## Project Structure

```
ideation-cli/
├── ideation.py          # Main entry point and CLI loop
├── conversation.py      # Conversation state and Claude API calls
├── prompts.py           # System prompt definitions
├── requirements.txt     # Python dependencies
└── README.md            # Usage documentation
```

---

## Implementation Steps

### 1. Project Scaffolding
- [ ] Create `ideation-cli/` directory under repo root
- [ ] Create `ideation-cli/requirements.txt` with `anthropic>=0.39.0`
- [ ] Create `ideation-cli/README.md` with usage instructions and example session

### 2. Dependencies
- [ ] Pin `anthropic>=0.39.0` in `requirements.txt`
- [ ] Add `python-dotenv>=1.0.0` for `.env`-based `ANTHROPIC_API_KEY` loading
- [ ] Document that Python 3.10+ is required

### 3. System Prompt Design (`prompts.py`)
- [ ] Define `IDEATION_SYSTEM_PROMPT` as a module-level constant
- [ ] Establish assistant as an ideation partner, not a task executor
- [ ] Instructions to: ask clarifying questions, offer multiple angles, build on prior turns
- [ ] Keep responses concise (3-5 ideas max per turn)
- [ ] End each response with an open-ended follow-up question

### 4. Conversation State and API Layer (`conversation.py`)
- [ ] Define `ConversationSession` class holding `messages: list[dict]`
- [ ] Implement `add_user_message(text: str)` method
- [ ] Implement `add_assistant_message(text: str)` method
- [ ] Implement `send(client: Anthropic) -> str` method calling `client.messages.create()`
- [ ] Handle `anthropic.APIError` and `anthropic.AuthenticationError` with clear errors
- [ ] Implement `reset()` method to wipe history
- [ ] Implement `save(path: str)` method to export conversation as JSON

### 5. Core Conversation Loop (`ideation.py`)
- [ ] Add argparse CLI: `--topic`, `--save`, `--no-color` flags
- [ ] Print welcome banner on startup
- [ ] Initialize `Anthropic()` client from env
- [ ] Enter `while True` input loop
- [ ] Handle special commands: `exit`/`quit`, `reset`, `save`, `help`
- [ ] Call `session.send(client)` on each user input
- [ ] Catch `KeyboardInterrupt` for clean exit

### 6. CLI UX Polish
- [ ] ANSI color: cyan for user prompt, default for Claude, red for errors
- [ ] Guard color with `--no-color` flag and `sys.stdout.isatty()` check
- [ ] Print horizontal rule between exchanges
- [ ] Show `Thinking...` indicator while awaiting response
- [ ] Wrap Claude responses at 80 chars using `textwrap.fill()`

### 7. Validation
- [ ] Manually run end-to-end with 5+ turns on a real topic
- [ ] Verify Claude responses end with follow-up questions
- [ ] Verify earlier context is preserved in later turns
- [ ] Verify `reset` wipes history correctly
- [ ] Verify `--save` produces readable JSON transcript

### 8. Documentation
- [ ] README: install, env var, CLI flags, example session
- [ ] Include "Tips for Good Ideation Sessions" section

---

## Implementation Sequence

1. `requirements.txt` and env setup
2. `prompts.py` (pure string, no dependencies)
3. `conversation.py` (core logic)
4. `ideation.py` CLI loop
5. UX polish
6. Documentation and end-to-end test

---

## Review

- [ ] All steps above marked complete
- [ ] End-to-end test with 5+ turns passes
- [ ] No hardcoded API keys anywhere in code
- [ ] README covers install, usage, and example session
