# Tiyora: setup

## Run on your computer
Terminal 1:

    cd backend
    pip install -r requirements.txt
    cp .env.example .env        # Windows: copy .env.example .env
    uvicorn main:app --reload

Terminal 2 (project folder): `python -m http.server 5500`, then open http://localhost:5500

## Keys (never put them in the website files or GitHub)
- Gemini (free tier): aistudio.google.com > Get API key -> GEMINI_API_KEY
- OpenAI (optional, paid): create a key at platform.openai.com (paid usage; set a spending limit) -> OPENAI_API_KEY
- Firebase: create a project, enable Firestore (production mode, which blocks public access),
  Project settings > Service accounts > Generate new private key. Put the JSON on one line
  in FIREBASE_CREDENTIALS. Without it, orders go to backend/orders.jsonl.

## Deploy
1. Push to GitHub.
2. Render.com > New > Blueprint > pick the repo (uses render.yaml). Add the two keys.
   Set ALLOWED_ORIGINS to your site's origin, e.g. https://yourname.github.io
3. In script.js, put the Render URL in the `const API` line.
4. GitHub > Settings > Pages > deploy from main branch.
