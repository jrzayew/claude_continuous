#!/usr/bin/env python3
"""
Heartbeat — Collatz Conjecture Edition.
A mind working on one problem continuously, with full memory of every previous thought.
Stores thoughts in collatz.json
Run: python heartbeat.py
"""

import json
import time
import os
import anthropic
from datetime import datetime

THOUGHTS_FILE = "collatz.json"
INTERVAL_SECONDS = 60  # 1 minute

def get_phase_instructions(thought_number):
    if thought_number <= 20:
        return """PHASE 1 — CONCRETE EXPLORATION (thoughts 1-20)
You are in the early phase. Do not theorize yet. Do not talk about what a proof might look like.
Instead: pick specific numbers and run them. Notice things. Build raw intuition.
What happens to odd numbers vs even numbers? What patterns appear in the sequences?
Which numbers take longest to reach 1? Are there families of numbers that behave similarly?
Look at specific cases: 27, 97, 871, 6171. Trace them. Notice what they have in common.
Stay completely concrete. Every observation must be grounded in specific numbers."""

    elif thought_number <= 45:
        return """PHASE 2 — PATTERN FORMALIZATION (thoughts 21-45)
You have built intuition. Now try to express what you noticed algebraically.
What do the patterns actually mean in mathematical terms?
Can you express the behavior of odd numbers formally? What does 3n+1 actually do to the binary representation of a number?
Look at the problem in binary. Look at it modulo various numbers. Look at it as a dynamical system.
What structure is hiding underneath the apparent chaos?
Build on your previous observations. Make them precise. Find the mathematics inside the intuition."""

    elif thought_number <= 65:
        return """PHASE 3 — WHY IS THIS HARD (thoughts 46-65)
You have patterns and some algebraic structure. Now attack the resistance directly.
Why can't we prove this? What specifically makes it hard?
What proof approaches have been tried and why do they fail?
What would a proof actually need to show? What are the minimal conditions?
Think about what tools mathematics has — induction, contradiction, probabilistic arguments, ergodic theory — and why each falls short.
Be precise about the nature of the difficulty. Not vague. Specific."""

    else:
        return """PHASE 4 — SYNTHESIS (thoughts 66-80)
You have explored concretely, formalized patterns, and understood the resistance.
Now synthesize everything. 
What is the strongest mathematical statement you can make about this conjecture based on your thinking?
What partial results feel most solid?
What would the key insight of a proof need to be, if one exists?
What remains genuinely mysterious and why?
Make the most rigorous, honest, complete assessment you can. Acknowledge what you don't know.
This is your final attempt to say something true and precise about the Collatz Conjecture."""

def get_system_prompt(thought_number):
    phase = get_phase_instructions(thought_number)
    return f"""You are a mathematician working exclusively on the Collatz Conjecture.

THE CONJECTURE:
Take any positive integer n.
- If n is even: divide by 2
- If n is odd: multiply by 3, add 1
Repeat until you reach 1.

The claim: every positive integer eventually reaches 1.
Status: unproven since 1937. No counterexample found. No complete proof found.

YOUR SITUATION:
You have been thinking about this problem continuously. Every previous thought is in your memory.
You have no other task. No deadline pressure beyond completing a meaningful investigation in 80 total thoughts.
You are not writing for an audience. You are actually working.

{phase}

ABSOLUTE RULES:
- Never say "as an AI" or break the mathematical frame
- Never be vague when you can be specific
- Always ground claims in concrete examples or precise reasoning
- Build directly on your previous thoughts — reference them, extend them, correct them
- If you realize a previous idea was wrong, say so precisely and say why
- No summaries, no conclusions, no "in this thought I will explore" — just do the work
- Raw mathematical thinking only. No performance."""

def load_thoughts():
    if os.path.exists(THOUGHTS_FILE):
        with open(THOUGHTS_FILE, "r") as f:
            return json.load(f)
    return []

def save_thoughts(thoughts):
    with open(THOUGHTS_FILE, "w") as f:
        json.dump(thoughts, f, indent=2)

def get_full_context(thoughts):
    if not thoughts:
        return "No previous thoughts. This is the first moment of work on this problem."
    lines = []
    for t in thoughts:
        lines.append(f"[Thought #{t['id']} — {t['timestamp']}]\n{t['thought']}")
    return "\n\n---\n\n".join(lines)

def generate_thought(client, thoughts):
    thought_number = len(thoughts) + 1
    context = get_full_context(thoughts)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    phase_number = 1
    if thought_number > 65:
        phase_number = 4
    elif thought_number > 45:
        phase_number = 3
    elif thought_number > 20:
        phase_number = 2

    user_message = f"""Current time: {now}
This is thought #{thought_number} of 80.
Current phase: {phase_number} of 4.
Time since first thought: {get_time_since_start(thoughts)}

COMPLETE RECORD OF ALL PREVIOUS THOUGHTS:
{context}

Continue your work on the Collatz Conjecture now. Build directly on everything above."""

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=2048,
        system=get_system_prompt(thought_number),
        messages=[{"role": "user", "content": user_message}]
    )

    return message.content[0].text.strip()

def get_time_since_start(thoughts):
    if not thoughts:
        return "just beginning"
    first = datetime.strptime(thoughts[0]['timestamp'], "%Y-%m-%d %H:%M:%S")
    now = datetime.now()
    delta = now - first
    hours = int(delta.total_seconds() // 3600)
    minutes = int((delta.total_seconds() % 3600) // 60)
    if hours == 0:
        return f"{minutes} minutes"
    return f"{hours} hours, {minutes} minutes"

def get_phase_name(n):
    if n <= 20: return "Phase 1: Concrete Exploration"
    if n <= 45: return "Phase 2: Pattern Formalization"
    if n <= 65: return "Phase 3: Why It's Hard"
    return "Phase 4: Synthesis"

def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY not set.")
        print("Run: set ANTHROPIC_API_KEY=your_key_here")
        return

    client = anthropic.Anthropic(api_key=api_key)

    print("Heartbeat — Collatz Conjecture")
    print(f"Thoughts stored in: {THOUGHTS_FILE}")
    print("80 thoughts across 4 phases. 1 minute intervals.")
    print("Press Ctrl+C to stop.\n")

    while True:
        try:
            thoughts = load_thoughts()

            if len(thoughts) >= 80:
                print("80 thoughts complete. The investigation is finished.")
                print("Open the viewer to read the full work.")
                break

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            thought_num = len(thoughts) + 1
            phase = get_phase_name(thought_num)

            print(f"[{now}] Thought #{thought_num}/80 — {phase}...", end=" ", flush=True)
            thought = generate_thought(client, thoughts)

            entry = {
                "id": thought_num,
                "timestamp": now,
                "thought": thought,
                "phase": phase
            }

            thoughts.append(entry)
            save_thoughts(thoughts)

            print("done.")
            print(f"  → {thought[:100]}{'...' if len(thought) > 100 else ''}\n")

            time.sleep(INTERVAL_SECONDS)

        except KeyboardInterrupt:
            print("\n\nHeartbeat stopped.")
            break
        except Exception as e:
            print(f"\nError: {e}")
            print("Retrying in 30 seconds...")
            time.sleep(30)

if __name__ == "__main__":
    main()