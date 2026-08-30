import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"


load_dotenv(dotenv_path=ENV_PATH)


class Settings:

    API_BASE_URL = os.getenv("API_BASE_URL", "https://shop.mts.ru/api/v1/cart/add")
    BASE_URL = os.getenv("BASE_URL", "https://shop.mts.ru")
    BROWSER = os.getenv("BROWSER", "chrome")


class Credentials:
    AUTH_TOKEN = os.getenv("AUTH_TOKEN")
