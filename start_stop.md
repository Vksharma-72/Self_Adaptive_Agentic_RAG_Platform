# Start and Stop Guide (Frontend + Backend)

This file explains exactly how to run the complete application locally for interview/demo use.

## What these scripts do

- `start.sh` starts **both backend and frontend**.
- `stop.sh` stops **both backend and frontend**.
- It prints the localhost URLs clearly in terminal.

---

## 1) Open terminal at project root

```bash
cd "/home/vk/Desktop/SuperProject /RAGproject"
```

---

## 2) Start complete application

```bash
./start.sh
```

When successful, terminal will show:
- Backend URL (FastAPI): `http://127.0.0.1:8000`
- API docs: `http://127.0.0.1:8000/docs`
- Frontend URL (Vite dev): `http://127.0.0.1:5173`

This means frontend and backend are both running and synced.

### Optional custom ports

```bash
BACKEND_PORT=8001 FRONTEND_PORT=5174 ./start.sh
```

---

## 3) Stop complete application

```bash
./stop.sh
```

This stops frontend and backend cleanly using stored PIDs, with fallback by port.

---

## 4) Logs (if needed during interview prep)

- Backend log: `backend.log`
- Frontend log: `frontend.log`

Check logs:

```bash
tail -f backend.log
tail -f frontend.log
```

---

## 5) Interview demo flow (recommended)

1. Run `./start.sh`
2. Open frontend: `http://127.0.0.1:5173`
3. Show backend docs quickly: `http://127.0.0.1:8000/docs`
4. Explain architecture flow (frontend → FastAPI → agents/retrieval)
5. After demo, run `./stop.sh`

---

## 6) Troubleshooting

### Port already in use
Stop old process:

```bash
./stop.sh
```

Or use different ports:

```bash
BACKEND_PORT=8001 FRONTEND_PORT=5174 ./start.sh
```

### Frontend dependencies missing
`start.sh` auto-runs `npm install` when `frontend/node_modules` is missing.

### Virtualenv missing
Script expects `rag/` or `venv/` at project root.

---

## 7) One-line summary

Use `./start.sh` to run frontend+backend together and `./stop.sh` to stop both safely.
