"""라우터에서 공통으로 사용하는 응답 도우미입니다."""
from fastapi.responses import JSONResponse


def not_ready(file_name: str, feature_name: str) -> JSONResponse:
    """아직 구현 전인 API가 호출되었을 때, 어느 파일을 고치면 되는지 친절히 안내합니다."""
    return JSONResponse(
        status_code=503,
        content={
            "detail": f"[{file_name}] '{feature_name}' 기능은 아직 구현 전입니다. 해당 파일을 열어 코드를 작성해 주세요.",
            "implemented": False,
        },
    )
