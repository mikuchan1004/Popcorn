"""POPCORN server entry point. Add new routers here; keep feature logic out of main.py."""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from core.config import FRONTEND, VERSION
from core.lifecycle import lifespan
from core.server import run as serve
from routers import system, home, search, movie_metadata, movies, people, trailers, images, pages, auth_bridge

app = FastAPI(title='POPCORN Movie Metadata API', version=VERSION, lifespan=lifespan,
              description='Read-only KMRD catalog and display metadata. ML and member data remain separate.')
origins = [x.strip() for x in os.getenv('POPCORN_CORS_ORIGINS', 'http://localhost:5500,http://127.0.0.1:5500,http://localhost:8080,http://127.0.0.1:8080').split(',') if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET'], allow_headers=['Accept'])
app.middleware('http')(auth_bridge.page_gate)
app.middleware('http')(pages.frontend_cache_policy)
app.include_router(auth_bridge.router)

app.include_router(system.router, tags=['System'])
app.include_router(home.router, tags=['Home'])
app.include_router(search.router, tags=['Search and genres'])
app.include_router(movie_metadata.router, tags=['TMDB metadata'])
app.include_router(movies.router, tags=['KMRD movies'])
app.include_router(people.router, tags=['People'])
app.include_router(trailers.router, tags=['Trailers'])
app.include_router(images.router, tags=['Images'])
app.mount('/assets', StaticFiles(directory=FRONTEND), name='assets')
app.include_router(pages.router)


def run():
    serve(app)


if __name__ == '__main__':
    run()
