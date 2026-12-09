# Pharos - prototype

## Run (demo mode, no video needed)
    pip install -r requirements.txt
    python -m streamlit run app.py
The dashboard starts the agent by itself. Use the sidebar buttons to trigger scenarios.

## Real detection on a video (YOLO)
    pip install -r requirements-detector.txt   # once
    python detector.py --video traffic.mp4 --location "Warraq Ring Road Bridge" --hazmat --show
Keep the dashboard running in another terminal. A truck/bus that stands still for 8+ seconds becomes an `abnormal_stop` event.
Note: the standard YOLO model cannot know the cargo type, so `--hazmat` is a demo flag. For smoke/fire pass `--smoke-model your_weights.pt`.

## Optional
- ANTHROPIC_API_KEY: the Alert Agent writes the alert text with Claude (Arabic + English).
- TELEGRAM_TOKEN and TELEGRAM_CHAT_ID: alerts are also sent to a Telegram chat.
- ESCALATE_AFTER=60: seconds before an unanswered alert escalates.

## Files
common.py (database + locations) | agent.py (risk, alert, escalation) | simulate.py (scenarios)
detector.py (computer vision) | app.py (dashboard)

## Public link
See DEPLOY_AR.md (Streamlit Cloud). The cloud version runs the dashboard + agents + simulation; the YOLO detector runs on a laptop.
Caps: MAX_TELEGRAM_PER_HOUR (default 20), MAX_LLM_PER_HOUR (default 30), ADMIN_CODE protects Reset.
