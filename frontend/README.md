# TradeMind AI Frontend

Phase 1 presentation dashboard for the TradeMind AI global trade intelligence project.

## Run locally

From this folder, install dependencies and start the development server:

```sh
npm install
npm run dev
```

Open the local URL printed by Vite. The dashboard and map load without the backend; map tiles require an internet connection. The assistant starts with a presentation greeting, and live opportunity searches require the orchestrator API at `http://localhost:8000`.

## Production build

```sh
npm run build
npm run preview
```
