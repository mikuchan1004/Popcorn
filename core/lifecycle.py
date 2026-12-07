"""Shared HTTP clients, caches and CSV startup lifecycle."""
from contextlib import asynccontextmanager
from kmrd_reader import get_catalog
from providers import Cache
import asyncio
import httpx
from core import config as config_module



@asynccontextmanager
async def lifespan(app):
    # Load the read-only CSV indexes once before serving requests.
    if (config_module.ROOT / "data" / "movies.csv").is_file():
        await asyncio.to_thread(get_catalog)
    async with httpx.AsyncClient(base_url=config_module.BASE, timeout=15.0, follow_redirects=False) as client:
        async with httpx.AsyncClient(base_url='https://www.omdbapi.com', timeout=12.0, follow_redirects=False) as omdb_client:
            app.state.client = client
            app.state.omdb_client = omdb_client
            app.state.omdb_cache = Cache()
            app.state.tmdb_cache = Cache()
            app.state.role_gate = asyncio.Semaphore(3)
            async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as wiki_client:
                app.state.wiki_client = wiki_client
                app.state.profile_cache = Cache(ttl=1800,limit=512)
                async with httpx.AsyncClient(timeout=12.0, follow_redirects=False) as image_client:
                    app.state.image_client = image_client
                    async with httpx.AsyncClient(base_url="https://www.googleapis.com/youtube/v3", timeout=8.0, follow_redirects=False) as youtube_client:
                        app.state.youtube_client = youtube_client
                        app.state.youtube_cache = Cache(ttl=21600,limit=2048)
                        app.state.youtube_gate = asyncio.Semaphore(1)
                        app.state.youtube_retry_at = 0
                        yield
