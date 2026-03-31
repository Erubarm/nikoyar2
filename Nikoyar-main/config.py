from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN")
ADMIN_IDS: list[int] = [int(i) for i in os.getenv("ADMIN_IDS", "").split(",") if i]
DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/nikoyar")
