# 🤖 CodeForge —  Autonomous Self-Correcting Code Generation Agent using LangGraph

**An AI assistant that writes its own code, tests it, and fixes its own mistakes — automatically, in a loop — until the code works correctly. It even switches to a backup AI if the main one is unavailable, and comes with a simple point-and-click webpage so anyone can use it, no coding required.**

---

## 📌 What This Project Does

You type what you want built, in plain English. The AI then:

1. **Plans** what needs to be done
2. **Writes a test** to check its own future work
3. **Writes the code**
4. **Runs the code** in a safe, isolated environment
5. **Checks if it passed or failed**
6. If it failed — **figures out why** and **fixes it**
7. **Repeats** the fix-and-retest cycle until it works (or runs out of tries)
8. **Shows you the final, working result**

No supervision needed in between. You ask, it works, you get a result.

---

## 🧠 Why This Is Different From a Regular Chatbot

A regular AI chatbot writes code once and stops — if it's wrong, *you* have to notice, debug it, and ask again.

This project closes that loop itself. It plays the role of **both the programmer and the reviewer**, checking its own work the same way a human developer would, before ever showing it to you.

---

## ⚙️ How It Works (In Order)

| Step | What Happens | In Plain Words |
|---|---|---|
| 1. Plan | The AI reads your request and outlines an approach | "Here's what I'm going to build and how" |
| 2. Write Tests | The AI writes a checklist to verify correctness | "Here's how I'll know if it actually works" |
| 3. Write Code | The AI writes the real code | "Here's my attempt" |
| 4. Run Tests | The code runs inside a locked-down sandbox | "Let's see if it actually works" |
| 5. Diagnose (if it failed) | The AI reads the error and explains the cause | "Here's what went wrong and why" |
| 6. Fix & Retry | The AI rewrites the code and tests again | "Let me try again" |
| 7. Finish | Once it passes (or runs out of attempts), it reports back | "Here's the final result" |

This loop is the core of the project — steps 3 through 6 repeat automatically until success.

---

## 🛟 Built-In Safety Nets

- **Backup AI provider**: If the main AI is slow, down, or rate-limited, the system automatically switches to a second AI provider — no manual intervention, no crash.
- **Isolated execution**: Code is run inside a Docker container with no network access, so nothing the AI writes can affect your computer or reach the internet.
- **No "wandering outside the project folder"**: The AI can only read and write files inside its assigned project folder — it can't touch anything else on your system.

---

## 🖥️ Two Ways to Use It

### Option 1 — Simple Webpage (recommended for non-technical users)
```bash
streamlit run streamlit_app.py
```
Type your request into a text box, click **"Build it"**, and watch plain-language progress updates as the AI works — no terminal, no code.

### Option 2 — Command Line (for developers)
```bash
python main.py "Write a function that checks if a string is a palindrome"
```

---

## 📁 What You Get at the End

- The actual working code, saved as real files
- A clear ✅ (passed) or ⚠️ (needs more attempts) result
- The full project folder you can open, copy, or build on

---

## 🔧 What's Under the Hood (For the Curious)

| Component | Role |
|---|---|
| **LangGraph** | Coordinates the plan → code → test → fix loop |
| **Groq / Mistral** | Primary AI model (fast responses) |
| **Anthropic Claude** | Backup AI model (automatic failover) |
| **Docker** | Safe, isolated sandbox for running generated code |
| **Streamlit** | The simple webpage interface |
| **Pytest** | Runs the tests that verify the code works |

---

## 🎯 What This Project Is Good For

- Small, clearly-defined coding tasks (a function, a class, a utility)
- Learning how AI agents can self-correct instead of needing constant human review
- Demonstrating real-world AI engineering concepts: fault tolerance, sandboxing, and autonomous loops — not just "prompt an AI and hope"

## 🚧 What It's *Not* (Honest Scope)

This isn't a tool for building entire applications unsupervised, and it isn't magic — it's only as good as the tests it writes for itself. It's best suited for focused, well-defined problems, not vague or massive projects.

---

## 🚀 Quick Start

```bash
# 1. Set up
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Add your API keys
cp .env.example .env
# (edit .env and paste in your keys)

# 3. Build the safety sandbox (recommended)
docker build -t coding-agent-sandbox ./docker

# 4. Run it
streamlit run streamlit_app.py
```

---

*Built with LangGraph — demonstrating autonomous, self-correcting AI agents with real-world reliability and safety considerations.*
