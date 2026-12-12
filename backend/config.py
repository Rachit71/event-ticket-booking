import os
from dotenv import load_dotenv

load_dotenv()

def required(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Set {name} in the local .env file.")
    return value
