# AJUPY AI Chat + Voice Assistant (MVP update)

This update extends the supplied AJUPY voice-assistant project with a website-information chatbot.

## What's included

- Existing FastAPI application and Gemini Live WebSocket voice assistant retained.
- New `POST /api/chat` endpoint for text chat.
- New `knowledge_base.json` drafted from publicly visible AJUPY website pages.
- `knowledge.py` provides simple keyword-based retrieval for the initial RAG-style MVP.
- Voice assistant system instructions now include the same AJUPY knowledge.
- `static/index.html` has Chat and Voice tabs in one interface.
- `test_chat_knowledge.py` tests the local knowledge retrieval.

## Knowledge base source pages

- https://ajupy.com/
- https://ajupy.com/about/
- https://ajupy.com/ajupy-ai-services-agentic-ai-generative-ai-automation/
- https://ajupy.com/ajupy-ai-pricing-plans-generative-agentic-ai-for-enterprises/
- https://ajupy.com/contact/

The knowledge base is a first draft from public website content, reviewed on 2026-12-01. Confirm commercial, policy, address, service-scope and pricing details with AJUPY before production. Some service categories are only listed in navigation and do not have enough public detail to describe confidently.

## Important: this is retrieval, not model fine-tuning

The Gemini model has not been fine-tuned or retrained. The app retrieves relevant AJUPY facts and provides them as context to Gemini (a lightweight RAG approach). This makes it easier to update company information without training a new model.

## Run locally on Windows / VS Code

1. Make a backup of your current working `ajupy-voice-agent` folder.
2. Extract this ZIP.
3. Copy the contents of the `ajupy-voice-agent-main` folder into your existing project folder, allowing the updated files to replace the old files.
4. Do **not** delete your existing `.env` file. This ZIP intentionally does not contain `.env`.
5. Open PowerShell in the project folder.
6. Activate your virtual environment:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

7. Install requirements:

   ```powershell
   pip install -r requirements.txt
   ```

8. Confirm that your existing `.env` contains your Gemini key:

   ```text
   GEMINI_API_KEY=your_existing_key
   ```

   Do not share this key or upload `.env` to GitHub.

9. Start the server:

   ```powershell
   uvicorn realtime_server:app --reload
   ```

10. Open:

   - Combined Chat + Voice UI: http://127.0.0.1:8000/ui
   - Health route: http://127.0.0.1:8000/

## Suggested manual tests

Chat:
- `What is AJUPY AI?`
- `What services does AJUPY provide?`
- `Do you provide AI voice agents?`
- `What is the published price for the AI chatbot?`
- `Which industries does AJUPY serve?`
- Ask about a detail not present in the knowledge base and check that the assistant does not invent an answer.

Voice:
- Switch to Voice assistant.
- Start conversation and ask the same AJUPY questions.
- Check that the assistant speaks and displays the transcript as before.

Offline knowledge tests:

```powershell
python -m unittest test_chat_knowledge.py -v
```

## API request example

`POST /api/chat`

```json
{
  "message": "What AI services does AJUPY provide?",
  "history": []
}
```

## Deployment notes

After local testing:
1. Review the changed files.
2. Commit and push to the existing GitHub repository.
3. Render should deploy from the connected repository.
4. Keep `GEMINI_API_KEY` configured in Render Environment Variables.
5. Test the deployed `/ui` page.

This makes the combined demo available on the Render URL. It does **not** automatically embed the widget into `ajupy.com`. Actual website embedding still requires the AJUPY website developer to add an iframe/widget snippet or integrate the frontend and API into the website.

## Current limitations

- The initial retrieval is keyword-based, not a vector database/embedding pipeline. It is a practical MVP foundation; improve it later with embeddings and a persistent vector store if the knowledge base grows.
- The chat conversation history is held in the browser tab and is not persistent across refreshes.
- No CRM, lead database, booking, phone-call provider, payment, WhatsApp or other business action integration is included.
- The voice assistant uses the same business facts in its system instruction; it does not yet perform retrieval per spoken turn.
- The existing Gemini Live model and API key must remain valid and enabled in the user's Google AI project.
