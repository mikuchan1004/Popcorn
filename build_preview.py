"""VS Code Live Server용 HTML을 다시 생성합니다. DB와 백엔드는 필요 없습니다."""
import shutil
from render_pages import ROOT, PAGES, render_page


def build():
    preview = ROOT / 'preview'
    preview.mkdir(exist_ok=True)
    # Jinja2가 처리한 HTML과 정적 리소스만 복사합니다. 원본은 templates/static입니다.
    shutil.copytree(ROOT / 'static', preview, dirs_exist_ok=True, ignore=shutil.ignore_patterns('uploads'))
    shutil.copy2(ROOT / 'preview_support' / 'preview-data.js', preview / 'preview-data.js')
    for filename in PAGES:
        (preview / filename).write_text(render_page(filename, static_preview=True), encoding='utf-8')
    print(f'Live Server 미리보기 {len(PAGES)}개 생성 완료: preview/index.html 또는 preview/test.html')


if __name__ == '__main__':
    build()
