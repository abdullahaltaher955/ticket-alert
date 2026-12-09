import os, requests
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("BOT_TOKEN")
r = requests.post(
    f"https://api.telegram.org/bot{token}/setWebhook",
    data={
        "url": os.getenv("WORKER_URL").rstrip("/") + "/webhook",
        "secret_token": os.getenv("WEBHOOK_SECRET"),
        "allowed_updates": '["message","callback_query"]',
    },
)
print(r.text)