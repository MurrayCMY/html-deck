"""Compare a converted deck against images exported from the original PPTX.

  python tests/compare_pptx.py sample.pptx converted.html ref_dir out_dir

ref_dir holds PowerPoint exports named 1.png, 2.png ... (see tests/export_pptx_png.ps1).
Writes side-by-side images (original | HTML | difference) and prints a per-slide
mean pixel difference so regressions show up as numbers, not just pictures.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from _deck import launch_browser, open_deck  # noqa: E402


def main():
    deck, ref, out = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    scores = []
    with sync_playwright() as p:
        b = launch_browser(p)
        page, errs = open_deck(b, deck)
        page.add_style_tag(content='*{animation:none!important}')
        n = page.evaluate('dk.state().total')
        for k in range(n):
            page.evaluate(f'dk.go({k})')
            page.wait_for_timeout(80)
            shot = out / f'html-{k + 1}.png'
            page.screenshot(path=str(shot))
            rp = ref / f'{k + 1}.png'
            if not rp.exists():
                continue
            a = Image.open(rp).convert('RGB').resize((1920, 1080))
            h = Image.open(shot).convert('RGB')
            d = ImageChops.difference(a, h)
            score = sum(ImageStat.Stat(d).mean) / 3
            scores.append(score)
            sheet = Image.new('RGB', (3 * 960 + 40, 540 + 20), (40, 40, 40))
            for j, im in enumerate((a, h, ImageChops.invert(d))):
                sheet.paste(im.resize((960, 540)), (10 + j * 970, 10))
            sheet.save(out / f'compare-{k + 1}.png')
            print(f'slide {k + 1}: mean diff {score:.2f}')
        b.close()
    if errs:
        print('JS errors:', errs)
    print('average', round(sum(scores) / max(len(scores), 1), 2))


if __name__ == '__main__':
    main()
