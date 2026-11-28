"""Create a new deck folder from the starter template.

  python new_deck.py my-deck --title "公司名 · 融资路演" [--theme navy]

Result:
  my-deck/deck.json        title, version, theme
  my-deck/slides/*.html    one or more <section class="s"> per file, built in name order
  my-deck/assets/          images referenced as assets/xxx.png (embedded at build time)
Then: python build_deck.py my-deck  ->  my-deck/dist/<name>-v1.html
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _deck import TEMPLATES, write  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--title', default='新的演示稿')
    ap.add_argument('--theme', default='forest', help='forest | navy | mono | path to a theme css')
    ap.add_argument('--lang', default='zh', choices=('zh', 'en'), help='UI & copy-check language (zh | en)')
    a = ap.parse_args()
    out = Path(a.folder)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f'{out} 已存在且不为空')
    shutil.copytree(TEMPLATES / 'starter' / 'slides', out / 'slides')
    (out / 'assets').mkdir(parents=True, exist_ok=True)
    name = re.sub(r'[\\/:*?"<>|\s]+', '-', out.name)
    write(out / 'deck.json', json.dumps({'title': a.title, 'name': name, 'version': 'v1', 'date': 'auto',
                                         'lang': a.lang, 'theme': a.theme, 'output': 'dist'}, ensure_ascii=False, indent=2) + '\n')
    print(f'✓ {out}：编辑 slides/*.html，然后运行 build_deck.py {out}')


if __name__ == '__main__':
    main()
