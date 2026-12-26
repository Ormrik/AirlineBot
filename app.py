import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from openpyxl import load_workbook
from streamlit.errors import StreamlitSecretNotFoundError


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "Airline_QA_Dataset_for_LLM_Training.xlsx"
load_dotenv(BASE_DIR / ".env")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
SUGGESTIONS = (
    "How much baggage can I bring?",
    "When does online check-in open?",
    "Can I get a refund?",
)


@st.cache_data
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


def get_api_key():
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return api_key

    try:
        return st.secrets.get("OPENAI_API_KEY")
    except StreamlitSecretNotFoundError:
        return None


def answer_question(question, knowledge_base, api_key):
    knowledge = "\n\n".join(
        f"ID: {entry['ID']} | Category: {entry['Category']}\n"
        f"Question: {entry['Question']}\nAnswer: {entry['Answer']}"
        for entry in knowledge_base
    )
    client = OpenAI(api_key=api_key)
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
    return response.output_text


st.set_page_config(page_title="SkyNova Support", page_icon="✦")
st.title("SkyNova Support")
st.caption("Your airline travel assistant")

try:
    knowledge_base = load_knowledge_base()
except (FileNotFoundError, ValueError) as error:
    st.error(f"Could not load the support dataset: {error}")
    st.stop()

st.caption(f"{len(knowledge_base)} data answers")
st.write(
    "Ask a question about bookings, baggage, check-in, flight changes, and more. "
    "Answers are based on SkyNova's support guide."
)

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! What would you like to know about your trip?"}
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

suggestion_columns = st.columns(len(SUGGESTIONS))
selected_question = None
for column, suggestion in zip(suggestion_columns, SUGGESTIONS):
    if column.button(suggestion, use_container_width=True):
        selected_question = suggestion

question = (st.chat_input("Ask a question about your flight...", max_chars=2000) or selected_question or "").strip()
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    api_key = get_api_key()
    with st.chat_message("assistant"):
        if not api_key:
            answer = (
                "OPENAI_API_KEY is not configured. Add it to your local .env file or "
                "to the app's Streamlit secrets, then try again."
            )
            st.error(answer)
        else:
            try:
                with st.spinner("Looking through the support guide..."):
                    answer = answer_question(question, knowledge_base, api_key)
                st.markdown(answer)
            except OpenAIError as error:
                answer = f"OpenAI request failed: {error}"
                st.error(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
