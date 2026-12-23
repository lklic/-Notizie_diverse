import sys, asyncio
from playwright.async_api import async_playwright
async def main(url, out, actions):
    async with async_playwright() as p:
        import glob; exe = sorted(glob.glob('/home/vitadmin/.cache/ms-playwright/chromium-*/chrome-linux*/chrome'))[-1]; b = await p.chromium.launch(executable_path=exe)
        pg = await b.new_page(viewport={'width': 1600, 'height': 1000})
        logs = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'ERR: {e}'))
        await pg.goto(url); await pg.wait_for_timeout(3500)
        for a in actions:
            exec(a, {'pg': pg, 'asyncio': asyncio}) if False else None
            if a.startswith('click:'): await pg.click(a[6:]); await pg.wait_for_timeout(1500)
            elif a.startswith('hover:'): 
                x, y = map(int, a[6:].split(',')); await pg.mouse.move(x, y); await pg.wait_for_timeout(800)
            elif a.startswith('hoversel:'): await pg.hover(a[9:]); await pg.wait_for_timeout(800)
        await pg.screenshot(path=out)
        print('\n'.join(logs[:20])); await b.close()
asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
