import os, requests
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("BOT_TOKEN")
chat_id = os.getenv("CHAT_ID")

r = requests.post(
    f"https://api.telegram.org/bot{token}/sendMessage",
    data={"chat_id": chat_id, "text": "Test alert, bot kaj korche!"},
)
print(r.status_code, r.text)