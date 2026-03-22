import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
ALERT_CHANNEL_ID = int(os.getenv("ALERT_CHANNEL_ID", "0"))
ALERT_INTERVAL = int(os.getenv("ALERT_INTERVAL", "300"))  # secondes entre chaque scan
