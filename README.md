# SkyNova Support Bot

A Streamlit chat app grounded in the Q&A entries in
`Airline_QA_Dataset_for_LLM_Training.xlsx`.

## Requirements

- Python 3.10 or later
- An OpenAI API key

## Run locally

1. Clone the repository and open its folder:

   ```powershell
   git clone https://github.com/Ormrik/AirlineBot.git
   cd AirlineBot
   ```

2. Install Python dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Create a `.env` file in the project folder and add your API key:

   ```text
   OPENAI_API_KEY=your-openai-api-key
   ```

   Never commit or share your `.env` file. It is excluded by `.gitignore`.

4. Start the app:

   ```powershell
   streamlit run app.py
   ```

5. Open the local URL printed by Streamlit.

## Deploy to Streamlit Community Cloud

1. Push the repository to GitHub, including `app.py`,
   `requirements.txt`, and the Excel dataset.
2. In Streamlit Community Cloud, create an app from the repository and set
   the main file path to `app.py`.
3. Add your key in the app's **Settings > Secrets**:

   ```toml
   OPENAI_API_KEY = "your-openai-api-key"
   ```

   The local `.env` file is excluded from Git and is not deployed with the app.
   Add the key to Streamlit secrets; do not commit it to GitHub.

## Publish changes to GitHub

From the project folder, add the GitHub repository as the `origin` remote if
it is not already configured, then commit and push:

```powershell
git remote add origin https://github.com/Ormrik/AirlineBot.git
git add app.py requirements.txt README.md .gitignore Airline_QA_Dataset_for_LLM_Training.xlsx
git commit -m "Add SkyNova support chatbot"
git push -u origin main
```

If `origin` is already configured, skip `git remote add origin`. If the
repository's default branch is not `main`, replace `main` with its branch name.
Do not add `.env` to Git; the OpenAI API key must remain private.

## Configuration and data

The app uses `gpt-4o-mini` by default. To use a different model, add
`OPENAI_MODEL=your-model-name` to `.env`. Questions and the support dataset are
sent to the OpenAI API to generate answers.

The policies and Q&A in the spreadsheet are fictional training data for
SkyNova Airways.
