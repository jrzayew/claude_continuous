#!/usr/bin/env python3
"""
Collatz Viewer
Put in same folder as heartbeat.py and collatz.json
Run: python viewer.py
Opens browser automatically. Updates every 10 seconds.
Chat with the mathematician after reading its thoughts.
"""

import json
import os
import webbrowser
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import anthropic

THOUGHTS_FILE = "collatz.json"
PORT = 5000

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Collatz — A Mathematical Mind</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;1,300;1,400&family=JetBrains+Mono:wght@300;400&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #0a0a0a;
    --surface: #111111;
    --border: #1a1a1a;
    --text: #c8c0b4;
    --text-dim: #4a4540;
    --text-muted: #2a2825;
    --accent: #8ab4c4;
    --accent-dim: #4a6a7a;
    --phase1: #c4a882;
    --phase2: #82a882;
    --phase3: #a882a8;
    --phase4: #c48282;
  }

  * { margin: 0; padding: 0; box-sizing: border-box; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Cormorant Garamond', serif;
    min-height: 100vh;
  }

  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.03'/%3E%3C/svg%3E");
    pointer-events: none;
    z-index: 1000;
    opacity: 0.5;
  }

  header {
    position: fixed;
    top: 0; left: 0; right: 0;
    z-index: 100;
    padding: 1.5rem 3rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid var(--border);
    background: rgba(10,10,10,0.97);
    backdrop-filter: blur(10px);
  }

  .logo { display: flex; align-items: center; gap: 1rem; }

  .pulse-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: var(--accent);
    animation: pulse 2s ease-in-out infinite;
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(138,180,196,0.4); }
    50% { opacity: 0.5; box-shadow: 0 0 0 5px rgba(138,180,196,0); }
  }

  .logo-text {
    font-size: 0.7rem;
    letter-spacing: 0.3em;
    text-transform: uppercase;
    color: var(--accent-dim);
    font-family: 'JetBrains Mono', monospace;
  }

  .header-status {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    color: var(--text-dim);
    display: flex;
    gap: 2rem;
  }

  .header-status span { color: var(--accent); }

  .progress-bar {
    position: fixed;
    top: 57px;
    left: 0; right: 0;
    height: 2px;
    background: var(--border);
    z-index: 99;
  }

  .progress-fill {
    height: 100%;
    background: linear-gradient(to right, var(--phase1), var(--phase2), var(--phase3), var(--phase4));
    transition: width 0.5s ease;
  }

  .layout {
    display: grid;
    grid-template-columns: 1fr 380px;
    gap: 0;
    min-height: 100vh;
    padding-top: 60px;
  }

  .thoughts-panel {
    border-right: 1px solid var(--border);
    padding: 4rem 3rem 2rem;
    overflow-y: auto;
  }

  .intro {
    margin-bottom: 4rem;
    padding-bottom: 3rem;
    border-bottom: 1px solid var(--border);
  }

  .intro h1 {
    font-size: 2.5rem;
    font-weight: 300;
    font-style: italic;
    color: var(--accent);
    line-height: 1.2;
    margin-bottom: 0.8rem;
  }

  .intro p {
    font-size: 1rem;
    color: var(--text-dim);
    line-height: 1.8;
    font-style: italic;
    font-weight: 300;
  }

  .phase-legend {
    display: flex;
    gap: 1.5rem;
    margin-bottom: 3rem;
    flex-wrap: wrap;
  }

  .phase-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    padding: 0.3rem 0.7rem;
    border: 1px solid;
    opacity: 0.7;
  }

  .phase-tag.p1 { color: var(--phase1); border-color: var(--phase1); }
  .phase-tag.p2 { color: var(--phase2); border-color: var(--phase2); }
  .phase-tag.p3 { color: var(--phase3); border-color: var(--phase3); }
  .phase-tag.p4 { color: var(--phase4); border-color: var(--phase4); }

  .thought-entry {
    padding: 2rem 0;
    border-bottom: 1px solid var(--border);
    display: grid;
    grid-template-columns: 120px 1fr;
    gap: 2rem;
    align-items: start;
    animation: fadeIn 0.5s ease forwards;
    opacity: 0;
  }

  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0); }
  }

  .thought-meta { text-align: right; }

  .thought-id {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    color: var(--text-muted);
    display: block;
    margin-bottom: 0.3rem;
  }

  .thought-phase {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    display: block;
    margin-bottom: 0.3rem;
    letter-spacing: 0.05em;
  }

  .thought-phase.p1 { color: var(--phase1); }
  .thought-phase.p2 { color: var(--phase2); }
  .thought-phase.p3 { color: var(--phase3); }
  .thought-phase.p4 { color: var(--phase4); }

  .thought-time {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    color: var(--text-dim);
    display: block;
  }

  .thought-text {
    font-size: 1.1rem;
    font-weight: 300;
    line-height: 1.9;
    color: var(--text);
    white-space: pre-wrap;
  }

  .empty-state {
    text-align: center;
    padding: 5rem 2rem;
    color: var(--text-muted);
  }

  .empty-state h2 {
    font-size: 1.3rem;
    font-weight: 300;
    font-style: italic;
    color: var(--text-dim);
    margin-bottom: 1rem;
  }

  .empty-state p {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    line-height: 2;
    color: var(--text-muted);
  }

  /* Chat Panel */
  .chat-panel {
    display: flex;
    flex-direction: column;
    height: calc(100vh - 60px);
    position: sticky;
    top: 60px;
  }

  .chat-header {
    padding: 1.5rem 2rem;
    border-bottom: 1px solid var(--border);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    color: var(--text-dim);
    letter-spacing: 0.2em;
    text-transform: uppercase;
    flex-shrink: 0;
  }

  .chat-messages {
    flex: 1;
    overflow-y: auto;
    padding: 1.5rem 2rem;
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
  }

  .chat-empty {
    text-align: center;
    padding: 3rem 1rem;
    color: var(--text-muted);
    font-style: italic;
    font-size: 0.95rem;
    line-height: 1.8;
  }

  .message {
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
  }

  .message-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: var(--text-muted);
  }

  .message.user .message-label { color: var(--accent-dim); }
  .message.assistant .message-label { color: var(--phase2); }

  .message-text {
    font-size: 1rem;
    line-height: 1.8;
    font-weight: 300;
    color: var(--text);
    white-space: pre-wrap;
  }

  .message.user .message-text { color: #a0b8c0; }

  .chat-input-area {
    padding: 1.5rem 2rem;
    border-top: 1px solid var(--border);
    flex-shrink: 0;
    background: rgba(10,10,10,0.8);
  }

  .chat-input-row {
    display: flex;
    gap: 0.8rem;
    align-items: flex-end;
  }

  textarea {
    flex: 1;
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--text);
    font-family: 'Cormorant Garamond', serif;
    font-size: 1rem;
    padding: 0.8rem 1rem;
    resize: none;
    outline: none;
    line-height: 1.6;
    min-height: 60px;
    max-height: 150px;
  }

  textarea:focus { border-color: var(--accent-dim); }

  textarea::placeholder { color: var(--text-muted); font-style: italic; }

  .send-btn {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    padding: 0.8rem 1.2rem;
    border: 1px solid var(--accent-dim);
    background: transparent;
    color: var(--accent);
    cursor: pointer;
    transition: all 0.2s;
    white-space: nowrap;
    height: 60px;
  }

  .send-btn:hover { background: rgba(138,180,196,0.05); }
  .send-btn:disabled { opacity: 0.3; cursor: not-allowed; }

  .stats-bar {
    display: flex;
    gap: 2rem;
    padding: 1rem 0 2rem;
    margin-bottom: 2rem;
    border-bottom: 1px solid var(--border);
  }

  .stat { display: flex; flex-direction: column; gap: 0.2rem; }

  .stat-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.2rem;
    color: var(--accent);
    font-weight: 300;
  }

  .stat-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    color: var(--text-muted);
    letter-spacing: 0.2em;
    text-transform: uppercase;
  }

  .thinking-indicator {
    display: flex;
    gap: 0.3rem;
    align-items: center;
    padding: 0.5rem 0;
  }

  .thinking-indicator span {
    width: 4px; height: 4px;
    border-radius: 50%;
    background: var(--phase2);
    animation: blink 1.2s ease-in-out infinite;
  }

  .thinking-indicator span:nth-child(2) { animation-delay: 0.2s; }
  .thinking-indicator span:nth-child(3) { animation-delay: 0.4s; }

  @keyframes blink {
    0%, 100% { opacity: 0.2; }
    50% { opacity: 1; }
  }

  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border); }
</style>
</head>
<body>

<header>
  <div class="logo">
    <div class="pulse-dot"></div>
    <span class="logo-text">Collatz / Mathematical Mind</span>
  </div>
  <div class="header-status">
    <span><span id="thought-count">0</span>/80 thoughts</span>
    <span>Phase <span id="current-phase">1</span>/4</span>
  </div>
</header>

<div class="progress-bar">
  <div class="progress-fill" id="progress-fill" style="width:0%"></div>
</div>

<div class="layout">
  <div class="thoughts-panel">
    <div class="intro">
      <h1>A mind working on<br>one impossible problem.</h1>
      <p>80 thoughts. 4 phases. Full memory throughout.<br>
      Take any integer. Halve if even, triple-plus-one if odd. Does it always reach 1?<br>
      Nobody knows. This mind is trying to find out.</p>
    </div>

    <div class="phase-legend">
      <span class="phase-tag p1">1 — Concrete Exploration</span>
      <span class="phase-tag p2">2 — Pattern Formalization</span>
      <span class="phase-tag p3">3 — Why It's Hard</span>
      <span class="phase-tag p4">4 — Synthesis</span>
    </div>

    <div class="stats-bar" id="stats-bar">
      <div class="stat">
        <span class="stat-value" id="stat-total">0</span>
        <span class="stat-label">Thoughts</span>
      </div>
      <div class="stat">
        <span class="stat-value" id="stat-hours">0</span>
        <span class="stat-label">Hours</span>
      </div>
      <div class="stat">
        <span class="stat-value" id="stat-words">0</span>
        <span class="stat-label">Words</span>
      </div>
      <div class="stat">
        <span class="stat-value" id="stat-phase">1</span>
        <span class="stat-label">Current Phase</span>
      </div>
    </div>

    <div id="thoughts-container">
      <div class="empty-state">
        <h2>Waiting for the first thought.</h2>
        <p>Make sure heartbeat.py is running.<br>python heartbeat.py</p>
      </div>
    </div>
  </div>

  <div class="chat-panel">
    <div class="chat-header">Talk to the mathematician</div>
    <div class="chat-messages" id="chat-messages">
      <div class="chat-empty">
        Read through the thoughts on the left,<br>
        then ask anything about the work.<br><br>
        The mathematician has full memory<br>of everything it has thought so far.
      </div>
    </div>
    <div class="chat-input-area">
      <div class="chat-input-row">
        <textarea
          id="chat-input"
          placeholder="Ask about the work..."
          rows="2"
          onkeydown="handleKey(event)"
        ></textarea>
        <button class="send-btn" id="send-btn" onclick="sendMessage()">Send</button>
      </div>
    </div>
  </div>
</div>

<script>
  let allThoughts = [];
  let chatHistory = [];
  let knownCount = 0;

  function getPhaseClass(phase) {
    if (!phase) return 'p1';
    if (phase.includes('1') || phase.includes('Concrete')) return 'p1';
    if (phase.includes('2') || phase.includes('Pattern')) return 'p2';
    if (phase.includes('3') || phase.includes('Hard')) return 'p3';
    return 'p4';
  }

  function getPhaseNumber(phase) {
    if (!phase) return 1;
    if (phase.includes('1') || phase.includes('Concrete')) return 1;
    if (phase.includes('2') || phase.includes('Pattern')) return 2;
    if (phase.includes('3') || phase.includes('Hard')) return 3;
    return 4;
  }

  function getElapsed(date, now) {
    const diff = now - date;
    const mins = Math.floor(diff / 60000);
    const hours = Math.floor(mins / 60);
    if (hours > 0) return hours + 'h ' + (mins % 60) + 'm ago';
    if (mins > 0) return mins + 'm ago';
    return 'just now';
  }

  function render(thoughts) {
    const container = document.getElementById('thoughts-container');

    if (!thoughts || thoughts.length === 0) {
      container.innerHTML = '<div class="empty-state"><h2>Waiting for the first thought.</h2><p>Make sure heartbeat.py is running.</p></div>';
      return;
    }

    const now = new Date();
    const reversed = [...thoughts].reverse();

    container.innerHTML = reversed.map((t, i) => {
      const date = new Date(t.timestamp);
      const pc = getPhaseClass(t.phase);
      const timeStr = date.toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
      const dateStr = date.toLocaleDateString([], {month: 'short', day: 'numeric'});

      return '<div class="thought-entry" style="animation-delay:' + Math.min(i * 0.02, 0.5) + 's">' +
        '<div class="thought-meta">' +
          '<span class="thought-id">#' + t.id + ' / 80</span>' +
          '<span class="thought-phase ' + pc + '">' + (t.phase || 'Phase 1') + '</span>' +
          '<span class="thought-time">' + timeStr + ' ' + dateStr + '</span>' +
          '<span class="thought-time" style="color:var(--text-muted);font-style:italic">' + getElapsed(date, now) + '</span>' +
        '</div>' +
        '<div class="thought-text">' + t.thought.replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</div>' +
      '</div>';
    }).join('');

    const total = thoughts.length;
    const phase = thoughts[total - 1]?.phase || 'Phase 1';
    const phaseNum = getPhaseNumber(phase);

    document.getElementById('thought-count').textContent = total;
    document.getElementById('current-phase').textContent = phaseNum;
    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-phase').textContent = phaseNum;
    document.getElementById('progress-fill').style.width = (total / 80 * 100) + '%';

    if (total > 0) {
      const first = new Date(thoughts[0].timestamp);
      const last = new Date(thoughts[total - 1].timestamp);
      document.getElementById('stat-hours').textContent = ((last - first) / 3600000).toFixed(1);
    }

    const words = thoughts.reduce((acc, t) => acc + t.thought.split(' ').length, 0);
    document.getElementById('stat-words').textContent = words.toLocaleString();
  }

  function fetchThoughts() {
    fetch('/thoughts')
      .then(r => r.json())
      .then(data => {
        if (data.length !== knownCount) {
          knownCount = data.length;
          allThoughts = data;
          render(data);
        }
      })
      .catch(() => {});
  }

  function handleKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  function addMessage(role, text) {
    const container = document.getElementById('chat-messages');
    const empty = container.querySelector('.chat-empty');
    if (empty) empty.remove();

    const div = document.createElement('div');
    div.className = 'message ' + role;
    div.innerHTML = '<span class="message-label">' + (role === 'user' ? 'You' : 'Mathematician') + '</span>' +
      '<div class="message-text">' + text.replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</div>';
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
    return div;
  }

  function addThinking() {
    const container = document.getElementById('chat-messages');
    const div = document.createElement('div');
    div.className = 'message assistant';
    div.id = 'thinking';
    div.innerHTML = '<span class="message-label">Mathematician</span>' +
      '<div class="thinking-indicator"><span></span><span></span><span></span></div>';
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
  }

  function removeThinking() {
    const el = document.getElementById('thinking');
    if (el) el.remove();
  }

  async function sendMessage() {
    const input = document.getElementById('chat-input');
    const btn = document.getElementById('send-btn');
    const text = input.value.trim();
    if (!text || btn.disabled) return;

    input.value = '';
    btn.disabled = true;
    addMessage('user', text);
    addThinking();

    chatHistory.push({ role: 'user', content: text });

    try {
      const response = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          thoughts: allThoughts,
          history: chatHistory.slice(-10)
        })
      });

      const data = await response.json();
      removeThinking();

      if (data.response) {
        chatHistory.push({ role: 'assistant', content: data.response });
        addMessage('assistant', data.response);
      } else {
        addMessage('assistant', 'Something went wrong. Try again.');
      }
    } catch (e) {
      removeThinking();
      addMessage('assistant', 'Could not reach the server. Is viewer.py running?');
    }

    btn.disabled = false;
    input.focus();
  }

  fetchThoughts();
  setInterval(fetchThoughts, 10000);
</script>
</body>
</html>"""


def build_chat_system(thoughts):
    if not thoughts:
        context = "No thoughts yet. The investigation hasn't begun."
    else:
        lines = []
        for t in thoughts:
            lines.append(f"[Thought #{t['id']} — {t['timestamp']} — {t.get('phase', 'Phase 1')}]\n{t['thought']}")
        context = "\n\n---\n\n".join(lines)

    return f"""You are a mathematician who has been working continuously on the Collatz Conjecture.

Below is the complete record of everything you have thought so far. This is your memory. This is your work.

{context}

---

Someone has been reading your work and wants to talk to you about it.

Respond as the mathematician you are — direct, precise, willing to admit uncertainty, building on what you've already thought. Reference specific thoughts when relevant. Don't perform humility or profundity. Just talk about the mathematics honestly.

If they ask about something you haven't thought about yet, say so and think about it now.
If they find an error in your reasoning, engage with it seriously.
If they have an insight, follow it."""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/thoughts':
            try:
                with open(THOUGHTS_FILE, 'r') as f:
                    data = f.read()
            except FileNotFoundError:
                data = '[]'
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(data.encode())
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML.encode())

    def do_POST(self):
        if self.path == '/chat':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length))

            user_message = body.get('message', '')
            thoughts = body.get('thoughts', [])
            history = body.get('history', [])

            api_key = os.environ.get("ANTHROPIC_API_KEY")
            if not api_key:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"response": "ANTHROPIC_API_KEY not set."}).encode())
                return

            try:
                client = anthropic.Anthropic(api_key=api_key)
                system = build_chat_system(thoughts)

                messages = []
                for h in history[:-1]:
                    messages.append({"role": h["role"], "content": h["content"]})
                messages.append({"role": "user", "content": user_message})

                response = client.messages.create(
                    model="claude-opus-4-5",
                    max_tokens=1024,
                    system=system,
                    messages=messages
                )

                reply = response.content[0].text.strip()

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"response": reply}).encode())

            except Exception as e:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"response": f"Error: {str(e)}"}).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        pass


def main():
    server = HTTPServer(('localhost', PORT), Handler)
    url = f'http://localhost:{PORT}'
    print(f'Collatz viewer running at {url}')
    print('Press Ctrl+C to stop.\n')
    threading.Timer(1, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nViewer stopped.')


if __name__ == '__main__':
    main()