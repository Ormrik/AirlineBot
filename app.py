import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template_string, request
from openai import OpenAI
from openpyxl import load_workbook


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "Airline_QA_Dataset_for_LLM_Training.xlsx"
load_dotenv(BASE_DIR / ".env")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

app = Flask(__name__)


def load_knowledge_base():
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH.name}")

    workbook = load_workbook(DATASET_PATH, read_only=True, data_only=True)
    if "QA Dataset" not in workbook.sheetnames:
        raise ValueError("The workbook is missing the 'QA Dataset' sheet.")

    sheet = workbook["QA Dataset"]
    rows = sheet.iter_rows(values_only=True)
    headers = next(rows, None)
    if not headers:
        raise ValueError("The 'QA Dataset' sheet is empty.")

    column_indexes = {str(value).strip(): index for index, value in enumerate(headers) if value}
    required = ("ID", "Category", "Question", "Answer")
    if any(column not in column_indexes for column in required):
        raise ValueError("The 'QA Dataset' sheet must contain ID, Category, Question, and Answer columns.")

    entries = []
    for row in rows:
        entry = {
            column: str(row[column_indexes[column]]).strip()
            for column in required
            if column_indexes[column] < len(row) and row[column_indexes[column]] is not None
        }
        if all(entry.get(column) for column in required):
            entries.append(entry)

    if not entries:
        raise ValueError("No complete Q&A entries were found in the dataset.")
    return entries


KNOWLEDGE_BASE = load_knowledge_base()


PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SkyNova Support</title>
  <style>
    :root { color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; color: #17233c; background: #f3f6fb; }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px; }
    .app { width: min(100%, 780px); min-height: min(760px, calc(100vh - 48px)); display: flex; flex-direction: column; overflow: hidden; background: #fff; border: 1px solid #e3e9f2; border-radius: 22px; box-shadow: 0 20px 70px #273c5c14; }
    header { display: flex; align-items: center; gap: 14px; padding: 22px 26px; border-bottom: 1px solid #edf0f5; }
    .logo { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 15px; color: white; font-size: 23px; background: linear-gradient(145deg, #2875e8, #594ee8); }
    h1 { margin: 0; font-size: 18px; letter-spacing: -.3px; }
    .subtitle { margin: 4px 0 0; color: #738098; font-size: 13px; }
    .badge { margin-left: auto; padding: 7px 10px; border-radius: 999px; background: #eef5ff; color: #2865bd; font-size: 11px; font-weight: 700; white-space: nowrap; }
    .intro { padding: 28px 28px 18px; }
    .intro h2 { margin: 0 0 7px; font-size: 23px; letter-spacing: -.6px; }
    .intro p { margin: 0; color: #718098; font-size: 14px; line-height: 1.55; }
    .suggestions { display: flex; flex-wrap: wrap; gap: 8px; padding: 0 28px 18px; }
    .suggestion { border: 1px solid #e3e9f2; border-radius: 999px; color: #476080; background: #fff; padding: 9px 12px; font-size: 12px; cursor: pointer; }
    .suggestion:hover { border-color: #9ebcf0; color: #215eb4; background: #f7faff; }
    #messages { flex: 1; min-height: 190px; overflow-y: auto; padding: 8px 28px 24px; display: flex; flex-direction: column; gap: 16px; }
    .message { max-width: 88%; padding: 13px 15px; border-radius: 16px; font-size: 14px; line-height: 1.6; white-space: pre-wrap; overflow-wrap: anywhere; }
    .bot { align-self: flex-start; background: #f1f5fb; border-bottom-left-radius: 5px; }
    .user { align-self: flex-end; color: #fff; background: #326fe0; border-bottom-right-radius: 5px; }
    .source { color: #708099; font-size: 11px; margin-top: 7px; }
    .composer-wrap { padding: 16px 22px 20px; border-top: 1px solid #edf0f5; }
    form { display: flex; align-items: center; gap: 10px; padding: 7px 8px 7px 16px; border: 1px solid #dfe6f0; border-radius: 15px; box-shadow: 0 3px 12px #20334c08; }
    input { flex: 1; min-width: 0; padding: 9px 0; border: 0; outline: 0; color: #17233c; background: transparent; font: inherit; font-size: 14px; }
    input::placeholder { color: #9aa5b7; }
    button[type=submit] { width: 42px; height: 42px; border: 0; border-radius: 12px; color: #fff; background: #326fe0; cursor: pointer; font-size: 19px; }
    button[type=submit]:disabled { opacity: .55; cursor: wait; }
    .footnote { margin: 10px 0 0; text-align: center; color: #9aa5b7; font-size: 11px; }
    @media (max-width: 560px) { body { padding: 0; } .app { min-height: 100vh; border: 0; border-radius: 0; } header { padding: 18px; } .intro { padding: 24px 20px 16px; } .suggestions { padding: 0 20px 15px; } #messages { padding: 8px 20px 20px; } .message { max-width: 95%; } .composer-wrap { padding: 14px 14px 18px; } .badge { font-size: 10px; } }
  </style>
</head>
<body>
  <main class="app">
    <header>
      <div class="logo" aria-hidden="true">✦</div>
      <div><h1>SkyNova Support</h1><p class="subtitle">Your airline travel assistant</p></div>
      <span class="badge">{{ entry_count }} DATA ANSWERS</span>
    </header>
    <section class="intro">
      <h2>How can I help with your trip?</h2>
      <p>Ask a question about bookings, baggage, check-in, flight changes, and more. Answers are based on SkyNova's support guide.</p>
    </section>
    <div class="suggestions">
      <button class="suggestion" type="button">How much baggage can I bring?</button>
      <button class="suggestion" type="button">When does online check-in open?</button>
      <button class="suggestion" type="button">Can I get a refund?</button>
    </div>
    <section id="messages" aria-live="polite">
      <div class="message bot">Hello! I'm the SkyNova travel assistant. What would you like to know?</div>
    </section>
    <div class="composer-wrap">
      <form id="chat-form">
        <input id="question" autocomplete="off" placeholder="Ask a question about your flight..." aria-label="Your question">
        <button type="submit" aria-label="Send message">↑</button>
      </form>
      <p class="footnote">SkyNova is a fictional airline. Replies use the supplied training dataset.</p>
    </div>
  </main>
  <script>
    const form = document.getElementById("chat-form");
    const input = document.getElementById("question");
    const messages = document.getElementById("messages");
    const send = form.querySelector("button");

    function addMessage(text, role) {
      const bubble = document.createElement("div");
      bubble.className = `message ${role}`;
      bubble.textContent = text;
      messages.appendChild(bubble);
      messages.scrollTop = messages.scrollHeight;
    }

    document.querySelectorAll(".suggestion").forEach(button => {
      button.addEventListener("click", () => {
        input.value = button.textContent;
        form.requestSubmit();
      });
    });

    form.addEventListener("submit", async event => {
      event.preventDefault();
      const question = input.value.trim();
      if (!question || send.disabled) return;
      addMessage(question, "user");
      input.value = "";
      send.disabled = true;
      const pending = document.createElement("div");
      pending.className = "message bot";
      pending.textContent = "Looking through the support guide...";
      messages.appendChild(pending);
      messages.scrollTop = messages.scrollHeight;

      try {
        const response = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question })
        });
        const result = await response.json();
        pending.remove();
        if (!response.ok) throw new Error(result.error || "The request could not be completed.");
        addMessage(result.answer, "bot");
      } catch (error) {
        pending.remove();
        addMessage(error.message || "Something went wrong. Please try again.", "bot");
      } finally {
        send.disabled = false;
        input.focus();
      }
    });
  </script>
</body>
</html>"""


@app.get("/")
def home():
    return render_template_string(PAGE, entry_count=len(KNOWLEDGE_BASE))


@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True) or {}
    question = body.get("question", "")
    if not isinstance(question, str) or not question.strip():
        return jsonify(error="Please enter a question."), 400
    if len(question) > 2000:
        return jsonify(error="Please keep your question under 2,000 characters."), 400
    if not os.getenv("OPENAI_API_KEY"):
        return jsonify(error="OPENAI_API_KEY is not configured. Add it to the .env file and restart the app."), 503

    knowledge = "\n\n".join(
        f"ID: {entry['ID']} | Category: {entry['Category']}\n"
        f"Question: {entry['Question']}\nAnswer: {entry['Answer']}"
        for entry in KNOWLEDGE_BASE
    )
    try:
        client = OpenAI()
        response = client.responses.create(
            model=MODEL,
            instructions=(
                "You are a friendly customer-support assistant for SkyNova Airways. "
                "SkyNova is fictional. Answer the user's question using only the supplied dataset. "
                "You may combine relevant entries and paraphrase them, but do not invent policies, fees, "
                "or other facts. If the dataset does not answer the question, say that the support guide "
                "does not contain that information and suggest contacting SkyNova support. "
                "Keep the answer concise and clear. End with a 'Source:' line listing only the relevant "
                "dataset entry IDs (for example, 'Source: Q008, Q009')."
            ),
            input=f"SUPPORT DATASET:\n{knowledge}\n\nCUSTOMER QUESTION:\n{question.strip()}",
        )
    except Exception as error:
        app.logger.exception("OpenAI request failed")
        return jsonify(error=f"OpenAI request failed: {error}"), 502

    return jsonify(answer=response.output_text)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
