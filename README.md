# The Clean Code Bot

CLI tool that automates code refactoring and documentation using chain-of-thought LLM prompts.

Feed it a source file, and it returns a structured response with:

1. **[ANALYSIS]** — SOLID violations and code smells identified in the input.
2. **[PLAN]** — Concrete refactoring steps before any code is rewritten.
3. **[EXECUTION]** — The final, clean code with full docstrings / JSDoc.

## Quick start

```bash
# 1. Clone and set up
git clone https://github.com/<you>/clean_code_bot.git
cd clean_code_bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure your API key
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY (or GROQ_API_KEY)

# 3. Run
python clean_code_bot.py refactor examples/dirty_sample.py
```

## Usage

```
python clean_code_bot.py refactor [OPTIONS] FILE_PATH
```

| Option | Default | Description |
|--------|---------|-------------|
| `--provider` | `openai` | LLM backend: `openai` or `groq` |
| `--model` | env default | Override the model name |
| `--language` | from extension | Language label passed to the prompt |
| `-o / --output` | stdout | Write result to a file |

### Examples

```bash
# OpenAI (default)
python clean_code_bot.py refactor src/app.py

# Groq
python clean_code_bot.py refactor src/app.py --provider groq

# Save output
python clean_code_bot.py refactor src/app.py -o refactored.md
```

## Project structure

```
clean_code_bot/
├── clean_code_bot.py        # CLI entry point (click)
├── prompts/
│   └── cot_refactor.yaml    # CoT prompt template ([ANALYSIS] → [PLAN] → [EXECUTION])
├── utils/
│   ├── __init__.py
│   ├── llm_client.py        # LLMClient ABC + OpenAI / Groq implementations
│   ├── prompt_manager.py    # YAML template loader (string.Template)
│   └── security_sanitizer.py# Input validation & prompt-injection defense
├── examples/
│   ├── dirty_sample.py      # "Before" — globals, long function, no docs
│   └── clean_sample.py      # "After"  — typed, documented, SOLID-aligned
├── requirements.txt
├── .env.example
└── .gitignore
```

## Security

`SecuritySanitizer` runs before any text reaches the API:

- Rejects empty or oversized inputs.
- Strips control characters.
- Detects and redacts common prompt-injection patterns (instruction overrides, role reassignment, pseudo-markup tags).
- Applies a lightweight heuristic to verify the input looks like actual source code.

This is defense-in-depth; always review model output before executing it.

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | if `--provider openai` | OpenAI API key |
| `OPENAI_MODEL` | no | Override default model (`gpt-4o-mini`) |
| `GROQ_API_KEY` | if `--provider groq` | Groq API key |
| `GROQ_MODEL` | no | Override default model (`llama-3.3-70b-versatile`) |

## License

MIT
