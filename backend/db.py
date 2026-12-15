"""
====================================================================
[DB 연결 도우미] MariaDB(PyMySQL)를 안전하게 다루기 위한 공통 도구입니다.
====================================================================
[데이터 보존 및 보안 원칙]
1. 이 파일은 기존 테이블이나 데이터를 절대 자동으로 삭제/초기화하지 않습니다.
2. SQL에 값을 넣을 때는 문자열 더하기(+) 대신 반드시 %s 파라미터 바인딩을 사용하세요.
   (예시) query_one("SELECT * FROM movies WHERE movie_id = %s", (movie_id,))
3. 쓰기 작업(INSERT/UPDATE/DELETE) 중 오류가 나면 자동으로 rollback()하여 DB를 보호합니다.
"""
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple

import pymysql
from pymysql.cursors import DictCursor

from backend.config import (
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_TYPE,
    DB_USER,
    SQLITE_DB_PATH,
)


def is_mariadb() -> bool:
    """현재 .env 설정이 MariaDB(또는 MySQL)인지 확인합니다."""
    return DB_TYPE.strip().lower() in ("mariadb", "mysql")


@contextmanager
def get_db_connection():
    """
    DB 연결을 안전하게 열고, 작업이 끝나면(성공/실패 관계없이) 자동으로 닫아줍니다.
    """
    if is_mariadb():
        conn = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            charset="utf8mb4",      # 한글·이모지 깨짐 방지
            cursorclass=DictCursor, # 조회 결과를 {'컬럼명': 값} 딕셔너리로 반환
            connect_timeout=5,      # 5초 안에 응답 없으면 무한 대기 방지
            autocommit=False,       # 쓰기 작업은 commit()을 직접 호출할 때만 확정
        )
    else:
        SQLITE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(SQLITE_DB_PATH))
        conn.row_factory = sqlite3.Row

    try:
        yield conn
    finally:
        conn.close()


def _sqlite_sql(sql: str) -> str:
    """SQLite 실행 시 %s 파라미터 플레이스홀더를 ?로 변환합니다."""
    return sql.replace("%s", "?")


def query_all(sql: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
    """여러 줄(목록)을 조회할 때 사용합니다. (예: 영화 목록, 장르 목록)"""
    with get_db_connection() as conn:
        if is_mariadb():
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                return list(cursor.fetchall())
        rows = conn.execute(_sqlite_sql(sql), params).fetchall()
        return [dict(row) for row in rows]


def query_one(sql: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
    """한 줄(상세 정보·건수 등)을 조회할 때 사용합니다. 결과가 없으면 None을 반환합니다."""
    with get_db_connection() as conn:
        if is_mariadb():
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchone()
        row = conn.execute(_sqlite_sql(sql), params).fetchone()
        return dict(row) if row else None


def execute_write(sql: str, params: Tuple[Any, ...] = ()) -> int:
    """
    INSERT / UPDATE / DELETE 등 데이터 변경 시 사용합니다.
    성공하면 commit()으로 확정하고, 오류가 나면 rollback()으로 되돌립니다.
    반환값: 영향받은 행(row)의 수
    """
    with get_db_connection() as conn:
        try:
            if is_mariadb():
                with conn.cursor() as cursor:
                    affected_rows = cursor.execute(sql, params)
            else:
                cursor = conn.execute(_sqlite_sql(sql), params)
                affected_rows = cursor.rowcount
            conn.commit()
            return affected_rows
        except Exception:
            conn.rollback()
            raise


def check_db_connection() -> Dict[str, Any]:
    """실제 DB에 읽기 전용 쿼리를 보내 연결이 정상인지 확인합니다."""
    try:
        if is_mariadb():
            row = query_one(
                "SELECT DATABASE() AS db_name, VERSION() AS db_version, 1 AS ok"
            )
            return {
                "connected": bool(row and row.get("ok") == 1),
                "db_type": DB_TYPE,
                "db_name": row.get("db_name") if row else None,
                "db_version": row.get("db_version") if row else None,
            }
        row = query_one("SELECT 1 AS ok")
        return {
            "connected": bool(row and row.get("ok") == 1),
            "db_type": DB_TYPE,
            "db_name": SQLITE_DB_PATH.name,
            "db_version": "sqlite3",
        }
    except Exception as exc:
        return {
            "connected": False,
            "db_type": DB_TYPE,
            "error": str(exc),
        }