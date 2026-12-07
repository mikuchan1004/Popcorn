"""Paths, environment and API credentials."""
from dotenv import load_dotenv
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / '.env'
FRONTEND = ROOT / 'frontend'
load_dotenv(ENV_FILE, encoding='utf-8-sig')
BASE = 'https://api.themoviedb.org/3'
IMAGE_BASE = 'https://image.tmdb.org/t/p'
VERSION = '1.0.22'

def credentials():
    token = os.getenv('TMDB_READ_ACCESS_TOKEN', '').strip()
    if token.lower().startswith('bearer '):
        token = token[7:].strip()
    key = os.getenv('TMDB_API_KEY', '').strip()
    return token, key
