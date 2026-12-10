"""Jinja2 원본 → 일반 HTML 또는 서버 응답. 공통 렌더러입니다."""
import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parent
PAGES = json.loads((ROOT / 'pages.json').read_text(encoding='utf-8'))
COMMON_SCRIPTS = json.loads((ROOT / 'common_scripts.json').read_text(encoding='utf-8'))
environment = Environment(loader=FileSystemLoader(ROOT / 'templates'), autoescape=select_autoescape(['html']), undefined=StrictUndefined, keep_trailing_newline=True)


def render_page(filename: str, *, static_preview: bool = False, **context) -> str:
    """파일명으로 템플릿을 찾고, 공통 변수 및 팀이 전달한 데이터를 넣습니다.

    예: render_page('board.html', posts=posts). 템플릿의 for문은 팀이 직접 작성합니다.
    사용자 입력은 autoescape로 이스케이프합니다. 무분별한 |safe 사용 금지.
    """
    info = PAGES[filename]
    variables = {'page_title': info['page_title'], 'screen_id': info['screen_id'],
                 'asset_base': './' if static_preview else '/assets/',
                 'static_preview': static_preview, 'common_scripts': COMMON_SCRIPTS}
    # 페이지별 데이터만 추가하며 실행 환경 설정은 덮어쓰지 않습니다.
    variables = {**context, **variables}
    return environment.get_template(info['template']).render(**variables)
