#!/usr/bin/env python3
"""整合 UI 稿逐屏截图器。

把 ui-*-integrated-*.html 这类"一页里排了 N 个手机框"的整合稿，
拆成一屏一张 PNG，供逐屏肉眼核验（布局崩没崩、SVG 画对没画对、
有没有把说明文字混进手机框里）。

用法：
    python3 shots.py <稿件.html>                  # 全量
    python3 shots.py <稿件.html> A7 P4            # 只截指定屏
    python3 shots.py <稿件.html> --list           # 只列屏号，不截图
    python3 shots.py <稿件.html> --sheet          # 额外拼一张缩略图总览
    python3 shots.py <稿件.html> -o <目录>        # 指定输出目录（需要留图时用）

默认输出到系统临时目录下新建的 ui-shots-* 目录，不往稿件旁边写东西。
每屏的中间 HTML 截完即删，目录里只剩 PNG；看完图由调用方删掉整个目录。
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PAD = 14          # 画框四周留边
MIN_W = 520       # 无头 Chrome 的窗口再窄就会裁掉右边，截完再裁回实际宽度
DESK_FULL_W = 1440  # 后台稿常把 1440 宽的页面缩成小图放进稿里，截图时放大回原尺寸才看得清字

# 在原稿里隔离出第 i 屏：不抠 HTML 片段重拼页面，否则外层 class、多个 <style>、脚本填充的内容都会丢。
ISOLATE_JS = r"""
<script>
(function(){
  var SH='.phone-shell,.spec-shell,.desk-shell', TARGET=__TARGET__;
  function run(){
    var all=[].slice.call(document.querySelectorAll('.frame-tag,.phone-shell,.spec-shell,.desk-shell'));
    var shells=[];
    all.forEach(function(e){
      if(e.classList.contains('frame-tag')) shells.push(null);
      else if(shells.length && !shells[shells.length-1] && !(e.parentElement&&e.parentElement.closest(SH))) shells[shells.length-1]=e;
    });
    function fit(e){
      if(e.classList.contains('desk-shell')&&e.getBoundingClientRect().width<1000)
        e.style.setProperty('zoom',__DESK__/e.offsetWidth,'important');
    }
    if(TARGET<0){
      shells.forEach(function(e){ if(e) fit(e); });
      var r=shells.map(function(e){ if(!e) return null; var b=e.getBoundingClientRect(); return [Math.ceil(b.width),Math.ceil(b.height)]; });
      var o=document.createElement('pre'); o.id='__shots'; o.textContent='@@'+JSON.stringify(r)+'@@'; document.body.appendChild(o);
      return;
    }
    var el=shells[TARGET]; if(!el) return;
    var st=document.createElement('style');
    st.textContent='html,body{background:#FAF9FC!important;margin:0!important;padding:0!important;overflow:hidden!important}'
      +'body{padding:__PAD__px!important}'
      +'.__hide{display:none!important}'
      +'.__up{display:block!important;margin:0!important;padding:0!important;border:0!important;background:none!important;'
      +'box-shadow:none!important;width:max-content!important;max-width:none!important;min-width:0!important;height:auto!important;'
      +'transform:none!important;position:static!important;overflow:visible!important}';
    document.head.appendChild(st);
    fit(el);
    for(var n=el;n&&n!==document.body;n=n.parentElement){
      [].forEach.call(n.parentElement.children,function(x){
        if(x===n||/^(STYLE|SCRIPT|LINK|TEMPLATE)$/.test(x.tagName)) return;
        if(x.tagName.toLowerCase()==='svg'&&x.querySelector('symbol,defs')) return;
        x.classList.add('__hide');
      });
      if(n!==el) n.classList.add('__up');
    }
    window.scrollTo(0,0);
  }
  if(document.readyState==='complete') run(); else window.addEventListener('load',run);
})();
</script>
"""


# 屏名三种写法都认：<span class="frame-tag">A1 · 名称</span>（手机稿）、
# <div class="frame-tag"><b>F1</b>名称</div>（后台稿）、
# <div class="frame-tag"><span class="zh">A1 名称</span><span class="en">…</span></div>（双语稿）
TAG_OPEN = re.compile(r'<(span|div) class="frame-tag(?: [^"]*)?">')
PRIMES = str.maketrans({"′": "p", "'": "p", "’": "p", "″": "pp", "‴": "ppp"})


def screen_id(text: str) -> str:
    """「B1″ · 名称」→ B1pp。提案屏的撇号要保留成字母，否则会和原屏同名、互相覆盖。"""
    t = text.strip().translate(PRIMES)
    m = re.match(r"[A-Za-z]*\d+[a-z]*(?![A-Za-z])", t)
    return m.group(0) if m else re.sub(r"[^A-Za-z0-9]", "", re.split(r"\s*·\s*", t)[0]) or "X"


def parse_tag(src: str, m):
    """→ (屏名, 屏号)。双语稿只取中文那份。"""
    tok = re.compile(rf"<{m.group(1)}\b|</{m.group(1)}>")
    depth, end = 0, m.end()
    for t in tok.finditer(src, m.start()):
        depth += 1 if not t.group(0).startswith("</") else -1
        if depth == 0:
            end = t.start()
            break
    raw = re.sub(r'<span class="en">.*?</span>', "", src[m.end():end], flags=re.S)
    b = re.match(r"\s*<b>([^<]*)</b>(.*)", raw, re.S)
    if b:
        raw = f"{b.group(1)} · {b.group(2)}"
    label = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
    return label, screen_id(label)


def screens_of(src_html: str):
    """→ [(屏号, 屏名)]，顺序和页面里 .frame-tag 的顺序一致。"""
    out, used = [], {}
    for m in TAG_OPEN.finditer(src_html):
        label, name = parse_tag(src_html, m)
        used[name] = used.get(name, 0) + 1
        if used[name] > 1:
            print(f"  ! 屏号 {name} 重复，第 {used[name]} 个存成 {name}_{used[name]}")
            name = f"{name}_{used[name]}"
        out.append((name, label))
    return out


def build(src_html: str, base: str, target: int) -> str:
    js = (ISOLATE_JS.replace("__TARGET__", str(target)).replace("__PAD__", str(PAD))
          .replace("__DESK__", str(DESK_FULL_W)))
    page = re.sub(r"<head([^>]*)>", lambda m: f'<head{m.group(1)}><base href="{base}">', src_html, count=1)
    if page == src_html:
        page = f'<base href="{base}">' + page
    k = page.rfind("</body>")
    return page[:k] + js + page[k:] if k >= 0 else page + js


def chrome(url: str, *args):
    return subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=4000",
         "--force-device-scale-factor=2", *args, url],
        capture_output=True, timeout=180, text=True)


def crop(png: str, w: int, h: int):
    try:
        from PIL import Image
    except ImportError:
        return
    im = Image.open(png)
    im.crop((0, 0, min(im.width, w * 2), min(im.height, h * 2))).save(png)


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("html")
    ap.add_argument("screens", nargs="*", help="屏号，如 A7 P4；留空=全部")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sheet", action="store_true", help="额外拼一张总览图")
    a = ap.parse_args()

    src = os.path.abspath(a.html)
    html = open(src, encoding="utf-8").read()
    screens = screens_of(html)
    if not screens:
        sys.exit('一屏都没认出来：稿里没有 class="frame-tag" 的屏名')

    if a.list:
        for n, label in screens:
            print(f"  {n:6} {label}")
        return

    if a.out:
        out = os.path.abspath(a.out)
        os.makedirs(out, exist_ok=True)
    else:
        out = tempfile.mkdtemp(prefix="ui-shots-")

    if not os.path.exists(CHROME):
        sys.exit(f"找不到 Chrome：{CHROME}")

    want = {screen_id(x) for x in a.screens} or None
    base = pathlib.Path(os.path.dirname(src)).as_uri() + "/"  # 稿里相对路径的图片才加载得到
    f = os.path.join(out, "_page.html")

    open(f, "w", encoding="utf-8").write(build(html, base, -1))
    got = re.search(r"@@(\[.*?\])@@", chrome(f"file://{f}", "--window-size=1600,1000", "--dump-dom").stdout, re.S)
    sizes = json.loads(got.group(1)) if got else None
    if sizes is None or len(sizes) != len(screens):
        os.remove(f)
        sys.exit(f"量不到画框：源码里 {len(screens)} 个屏名，页面里 {len(sizes or [])} 个，稿件结构可能有问题")

    done, missed = [], []
    for i, (name, label) in enumerate(screens):
        if want and name not in want:
            continue
        if not sizes[i] or not sizes[i][1]:
            missed.append(name)
            print(f"  ! {name} 屏名后面没有 .phone-shell / .spec-shell / .desk-shell，跳过")
            continue
        w, h = sizes[i][0] + PAD * 2, sizes[i][1] + PAD * 2
        png = os.path.join(out, f"{name}.png")
        open(f, "w", encoding="utf-8").write(build(html, base, i))
        chrome(f"file://{f}", f"--window-size={max(w, MIN_W)},{h + 100}", f"--screenshot={png}")
        ok = os.path.exists(png)
        if ok:
            crop(png, w, h)
        done.append((name, png, ok))
        print(f"  {name:6} {'✓' if ok else '✗'} {w - PAD * 2}×{h - PAD * 2}  {label[:44]}")
    os.remove(f)
    if missed:
        print(f"! 有 {len(missed)} 屏没截到：{' '.join(missed)}")

    if not done:
        sys.exit("没有匹配到任何屏，用 --list 看有哪些屏号")
    print(f"\n→ {out}")

    if a.sheet:
        try:
            from PIL import Image
        except ImportError:
            print("! 需要 Pillow 才能拼总览图：pip install Pillow")
            return
        ims = [Image.open(p) for _, p, ok in done if ok]
        w, h = ims[0].size
        tw, th = int(w * 0.38), int(h * 0.38)
        cols = min(7, len(ims))
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * th), "white")
        for k, im in enumerate(ims):
            im.thumbnail((tw, th))
            sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
        sp = os.path.join(out, "_sheet.png")
        sheet.save(sp)
        print(f"→ {sp}")


if __name__ == "__main__":
    main()
