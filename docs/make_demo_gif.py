"""Record docs/demo.gif for the README: slides, thumbnail grid, edit mode, PDF dialog.
  python docs/make_demo_gif.py examples/demo-deck/dist/demo-deck-v1.html
"""
import io
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from _deck import file_url, launch_browser  # noqa: E402

W, H = 1280, 720


def main():
    deck = Path(sys.argv[1]).resolve()
    out = Path(__file__).parent / 'demo.gif'
    frames, durs = [], []
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = launch_browser(p)
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.goto(file_url(deck))
        pg.wait_for_function('window.dk && document.fonts.status === "loaded"')
        pg.wait_for_timeout(3200)

        def snap(ms):
            frames.append(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'))
            durs.append(ms)
        snap(1400)
        for _ in range(2):
            pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(400); snap(1100)
        pg.mouse.move(600, 400); pg.keyboard.press('g'); pg.wait_for_timeout(400); snap(1800)
        pg.keyboard.press('ArrowRight'); pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(200); snap(900)
        pg.keyboard.press('Escape'); pg.evaluate('dk.go(1)'); pg.wait_for_timeout(400)
        pg.keyboard.press('e'); pg.wait_for_timeout(300)
        pg.locator('section.s.dk-on h2.title').click(); pg.keyboard.press('End'); pg.wait_for_timeout(200); snap(900)
        for ch in '（现场改字）':
            pg.keyboard.type(ch); pg.wait_for_timeout(60)
        snap(1600)
        pg.keyboard.press('Escape'); pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        pg.mouse.move(700, 420); pg.keyboard.press('p'); pg.wait_for_timeout(300)
        pg.keyboard.type('仅供评估 · 2026-11-26'); pg.wait_for_timeout(200); snap(2000)
        b.close()
    pal = [f.resize((960, 540), Image.LANCZOS).quantize(colors=128, method=Image.Quantize.MEDIANCUT) for f in frames]
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=durs, loop=0, optimize=True)
    print(out, f'{out.stat().st_size / 1024:.0f} KB')


if __name__ == '__main__':
    main()
