"""
====================================================================
POPCORN 메인 실행 파일 (FastAPI + Jinja2)
====================================================================
이 파일은 전체 교통정리만 담당합니다.
실제 기능(회원, 영화, 게시판 등)을 수정할 때는 `backend/routers/` 폴더 안의
담당 파일을 열어 작업하는 것이 훨씬 편하고 안전합니다!
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.config import ALLOW_ADMIN_DEV, APP_TITLE, APP_VERSION, SERVER_HOST, SERVER_PORT
from backend.routers import admin, ai, auth, board, catalog, health, images, mypage, support
from render_pages import PAGES, ROOT, render_page

app = FastAPI(title=APP_TITLE, version=APP_VERSION)

# --------------------------------------------------------------------
# 1. 기능별 백엔드 API 라우터 등록 (새로운 기능 파일이 생기면 여기에 1줄 추가)
# --------------------------------------------------------------------
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(board.router)
app.include_router(mypage.router)
app.include_router(support.router)
app.include_router(admin.router)
app.include_router(ai.router)
app.include_router(images.router)

# --------------------------------------------------------------------
# 2. 화면(HTML) 페이지 라우터
# --------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/assets/index.html")


@app.get("/test", include_in_schema=False)
def review_tool():
    return RedirectResponse("/assets/test.html")


@app.get("/sw.js", include_in_schema=False)
def unregister_service_worker():
    return Response(
        content=(
            "self.addEventListener('install', () => self.skipWaiting());\n"
            "self.addEventListener('activate', (e) => e.waitUntil(self.registration.unregister()));\n"
        ),
        media_type="application/javascript",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/assets/{name}.html", response_class=HTMLResponse, include_in_schema=False)
def page(name: str, request: Request):
    filename = name + ".html"
    if filename not in PAGES:
        raise HTTPException(404, "페이지 없음")
    if PAGES[filename]["screen_id"].startswith("admin") and not ALLOW_ADMIN_DEV:
        try:
            user = auth.get_current_user(request)
            if str(user.get("role") or "").strip().lower() != "admin":
                return RedirectResponse("/assets/forbidden.html")
        except HTTPException:
            return RedirectResponse("/assets/forbidden.html")
    return HTMLResponse(render_page(filename))


# --------------------------------------------------------------------
# 3. 아직 라우터에 등록되지 않은 /api/... 주소 처리 (항상 API 라우터 뒤에 위치)
# --------------------------------------------------------------------
@app.api_route(
    "/api/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    include_in_schema=False,
)
def not_implemented(path: str):
    return JSONResponse(
        {"detail": f"아직 등록되지 않은 백엔드 API입니다: /api/{path}"},
        status_code=503,
    )


# --------------------------------------------------------------------
# 4. 정적 파일(CSS, JS, 장르 이미지) 제공 (항상 HTML 라우터 뒤에 위치)
# --------------------------------------------------------------------
app.mount("/assets", StaticFiles(directory=ROOT / "static"), name="assets")


if __name__ == "__main__":
    import uvicorn

    print("=" * 60)
    print(f"POPCORN 서버 시작: http://{SERVER_HOST}:{SERVER_PORT}/")
    print(f"API 테스트 문서(Swagger): http://{SERVER_HOST}:{SERVER_PORT}/docs")
    print("종료하려면 이 창에서 Ctrl + C 를 누르세요.")
    print("=" * 60)
    uvicorn.run("main:app", host=SERVER_HOST, port=SERVER_PORT, reload=True)
