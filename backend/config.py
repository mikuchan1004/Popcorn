"""
====================================================================
[설정 파일] 주인님(또는 팀원)이 가장 먼저 확인하고 수정하는 곳입니다.
====================================================================
- OMDb, TMDB, YouTube API 키와 DB 비밀번호는 이 파일에 직접 적지 말고
  프로젝트 최상단의 `.env` 파일에 적어주세요. (자동으로 불러옵니다)
"""
import os
from pathlib import Path

# 프로젝트 최상위 폴더 경로 (자동 계산되므로 수정하지 마세요)
BASE_DIR = Path(__file__).resolve().parent.parent

# .env 파일이 있으면 자동으로 불러옵니다 (python-dotenv 설치 시)
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass

# --------------------------------------------------------------------
# 1. 외부 영화·영상 API 키 (.env 파일에서 자동으로 불러옵니다)
# --------------------------------------------------------------------
OMDB_API_KEY = os.getenv("OMDB_API_KEY", "").strip()
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "").strip()

# --------------------------------------------------------------------
# 2. 서버 실행 설정 (필요할 때만 수정하세요)
# --------------------------------------------------------------------
APP_TITLE = "POPCORN 백엔드 개발 서버"
APP_VERSION = "1.0.22"
SERVER_HOST = os.getenv("SERVER_HOST", "127.0.0.1")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))

# 관리자 페이지(/assets/admin*.html) 개발 중 임시 접근 허용 여부
# - 기본값 False: 원본 보안 정책 유지 (관리자 페이지 접근 시 forbidden.html로 이동)
# - True로 바꾸면 로컬에서 관리자 화면을 바로 확인할 수 있습니다 (실서비스 배포 전 반드시 False!)
ALLOW_ADMIN_DEV = os.getenv("ALLOW_ADMIN_DEV", "false").lower() == "true"

# 백엔드 실제 DB/API 연결 완료 여부 (/api/health 응답에 표시됩니다)
BACKEND_CONNECTED = os.getenv("BACKEND_CONNECTED", "false").lower() == "true"

# --------------------------------------------------------------------
# 3. 데이터베이스(DB) 설정 (.env 파일에서 값을 가져옵니다)
# --------------------------------------------------------------------
# 사용할 DB 종류: "sqlite" (연습용/로컬) 또는 "mysql" / "mariadb"
DB_TYPE = os.getenv("DB_TYPE", "sqlite")

# SQLite 사용 시 파일 위치 (프로젝트 폴더/database/popcorn.db)
SQLITE_DB_PATH = BASE_DIR / os.getenv("SQLITE_DB_PATH", "database/popcorn.db")

# MySQL / MariaDB 사용 시 접속 정보 (.env 파일에 입력)
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "popcorn")

# 보안 시크릿 키 (.env 파일에 입력)
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-this-in-env")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
