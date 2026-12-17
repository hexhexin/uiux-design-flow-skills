"""整合稿 design token 核对：列出稿子里用到的字号 / 行高 / 间距，标出不在项目 token 表里的值。

用法（在项目根目录执行）：
    python3 .claude/skills/ui-ux-design-flow/token_audit.py <稿件.html> [--config .claude/ui-ux-design-flow.config.md]

token 表从配置文件里这样一行注释读取：
    <!-- tokens: font-size=9,10,...; line-height=1,1.2,...; space=0,2,4,... -->

这是「对比」不是「评判」：脚本只告诉你稿子里一共用了几种值、哪些不在 token 表里、出现在哪几屏。
不在表里的值不一定错（代码里也有写死的页面），但每一个都要能在代码里找到出处。
另外检查：稿子是否依赖在线字体（离线截图会退回系统字体，行高不可信）；
若 tokens 行有 surface=…，列出「不在表里的底色上放白色圆角卡片」的屏（12-11 加，防自创浅底 + 白卡）。
"""
import argparse
import re
import sys
from collections import defaultdict

PROPS = {
    'font-size': 'font-size',
    'line-height': 'line-height',
    'margin': 'space', 'margin-top': 'space', 'margin-bottom': 'space',
    'margin-left': 'space', 'margin-right': 'space',
    'padding': 'space', 'padding-top': 'space', 'padding-bottom': 'space',
    'padding-left': 'space', 'padding-right': 'space',
    'gap': 'space', 'row-gap': 'space', 'column-gap': 'space',
}


def load_tokens(config_path):
    text = open(config_path, encoding='utf-8').read()
    # 取最后一行：说明文字里提到 "<!-- tokens: ... -->" 时不会被误读
    found = re.findall(r'<!--\s*tokens:(.*?)-->', text)
    m = found[-1] if found else None
    if m and '{{' in m:
        sys.exit(f'配置文件里的 tokens 行还是模板占位符，没填真实数字：{config_path}\n'
                 '按 SKILL.md 第 0 步「生成 token 表」从代码里扫出 token 填进去。')
    if not m:
        sys.exit(f'配置文件里没有 "<!-- tokens: ... -->" 行：{config_path}\n'
                 '按 SKILL.md 第 0 步「生成 token 表」从代码里扫出 token，写进配置文件 D 组（格式见 config.example.md）。')
    tokens = {}
    for part in m.split(';'):
        if '=' in part:
            k, v = part.split('=', 1)
            k = k.strip()
            if k == 'surface':
                tokens[k] = {norm_color(x) for x in v.split(',') if x.strip()}
            else:
                tokens[k] = {float(x) for x in v.split(',') if x.strip()}
    return tokens


# ---------- 页面底色 / 「浅底 + 白卡」检查（2026-12-11 加） ----------
# 背景：某份 App 稿的两个列表页在第三步自己加了灰底 / 浅紫底，再放白色圆角卡片、
# 卡与卡之间留 12 缝，和线上（白画布 + 通栏浅分隔线）对不上，都是操作者看图才发现。
# 这里只做提醒：找出「白底 + 圆角 + 外边距」的卡片，看它最近一层带底色的祖先是不是 token 里允许承载卡片的底色。

def norm_color(c):
    c = c.strip().lower()
    if c in ('white', '#fff'):
        return '#ffffff'
    m = re.fullmatch(r'#([0-9a-f]{3})', c)
    if m:
        return '#' + ''.join(ch * 2 for ch in m.group(1))
    return c


def parse_bg(decls):
    """从一串声明里取 background 颜色（只认纯色），没有返回 None。"""
    for decl in decls.split(';'):
        if ':' not in decl:
            continue
        prop, val = [x.strip().lower() for x in decl.split(':', 1)]
        if prop in ('background', 'background-color'):
            val = val.replace('!important', '').strip()
            m = re.match(r'(#[0-9a-f]{3,8}\b|white|var\(--[\w-]+\))', val)
            if m:
                return m.group(1)
            if val in ('none', 'transparent'):
                return 'transparent'
    return None


def prop_num(decls, prop):
    for decl in decls.split(';'):
        if ':' in decl:
            k, v = [x.strip() for x in decl.split(':', 1)]
            if k == prop:
                n = re.findall(r'(\d*\.?\d+)px', v)
                return max(map(float, n)) if n else 0.0
    return None


def audit_surfaces(html, tags, spans, allowed):
    from html.parser import HTMLParser
    css_vars = dict(re.findall(r'(--[\w-]+)\s*:\s*([^;}]+)', html))
    resolve = lambda c: norm_color(css_vars.get(c[4:-1], c) if c and c.startswith('var(') else (c or ''))
    rules = []  # (末段 class 集合, bg, radius, margin)
    for sm in re.finditer(r'<style>(.*?)</style>', html, flags=re.S):
        css = re.sub(r'/\*.*?\*/', '', sm.group(1), flags=re.S)
        for r in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
            body = r.group(2)
            bg, rad, mar = parse_bg(body), prop_num(body, 'border-radius'), prop_num(body, 'margin')
            if bg is None and rad is None and mar is None:
                continue
            for sel in r.group(1).split(','):
                last = sel.strip().split()[-1] if sel.strip() else ''
                if ':' in last:
                    continue
                cls = set(re.findall(r'\.([\w-]+)', last))
                if cls:
                    rules.append((cls, bg, rad, mar))

    def style_of(classes, inline):
        bg = rad = mar = None
        for cls, b, r, m in rules:  # 按源码顺序覆盖（不算优先级，够用来提醒）
            if cls <= classes:
                bg = b if b is not None else bg
                rad = r if r is not None else rad
                mar = m if m is not None else mar
        if inline:
            b, r, m = parse_bg(inline), prop_num(inline, 'border-radius'), prop_num(inline, 'margin')
            bg = b if b is not None else bg
            rad = r if r is not None else rad
            mar = m if m is not None else mar
        return resolve(bg) if bg else None, rad or 0, mar or 0

    VOID = {'br', 'img', 'input', 'hr', 'meta', 'link', 'source', 'path', 'circle', 'rect', 'use', 'line'}
    hits = defaultdict(set)

    class P(HTMLParser):
        def __init__(self, base):
            super().__init__(convert_charrefs=True)
            self.base, self.stack = base, []

        def handle_starttag(self, tag, attrs):
            if tag in VOID:
                return
            a = dict(attrs)
            bg, rad, mar = style_of(set((a.get('class') or '').split()), a.get('style'))
            if bg == '#ffffff' and rad >= 8 and mar > 0:
                parent = next((b for b in reversed(self.stack) if b and b != 'transparent'), None)
                if parent and parent != '#ffffff' and parent not in allowed:
                    line, _ = self.getpos()
                    pos = self.base + sum(len(x) + 1 for x in self.rawdata.split('\n')[:line - 1])
                    hits[parent].add(screen_of(html, pos, tags) or '?')
            self.stack.append(bg)

        def handle_endtag(self, tag):
            if tag not in VOID and self.stack:
                self.stack.pop()

    for a_, b_ in spans:
        p = P(a_)
        p.feed(html[a_:b_])
    return hits


def numbers(prop, value):
    """把一个声明值拆成数字；line-height 只认无单位倍数，其余只认 px。"""
    if prop == 'line-height':
        return [float(x) for x in re.findall(r'(?<![\d.])(\d*\.?\d+)(?![\d.]*(?:px|%|em|rem))', value)]
    return [float(x) for x in re.findall(r'(-?\d*\.?\d+)px', value)]


def screen_of(html, pos, tags):
    """位置 pos 属于哪一屏（取之前最近的 frame-tag）；在 <style> 里则返回选择器。"""
    best = None
    for p, name in tags:
        if p <= pos:
            best = name
        else:
            break
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('deck')
    ap.add_argument('--config', default='.claude/ui-ux-design-flow.config.md')
    ap.add_argument('--top', type=int, default=4, help='每个值最多列几处出处')
    a = ap.parse_args()

    tokens = load_tokens(a.config)
    html = open(a.deck, encoding='utf-8').read()
    # 屏号：frame-tag 第一段文字；也认 <div class="frame-tag"><span class="zh">B1 名称</span>… 这种双语写法（12-11 补）
    tags = []
    for m in re.finditer(r'class="frame-tag"[^>]*>(.{0,200})', html, flags=re.S):
        txt = re.sub(r'<[^>]+>', ' ', m.group(1)).strip()
        if txt:
            tags.append((m.start(), re.split(r'[·\s]', txt, 1)[0]))

    used = defaultdict(lambda: defaultdict(set))  # kind -> value -> {出处}

    # 只核手机框内：先切出每个 .phone-shell 的范围（按 div 嵌套配对），框外的说明区 / 流程条不算
    spans = []
    for m in re.finditer(r'<div class="phone-shell"', html):
        depth, i = 0, m.start()
        for t in re.finditer(r'<div\b|</div>', html[m.start():]):
            depth += 1 if t.group(0) != '</div>' else -1
            if depth == 0:
                spans.append((m.start(), m.start() + t.end()))
                break
    inside = lambda pos: any(a <= pos < b for a, b in spans)
    cls_in, cls_out = set(), set()
    for m in re.finditer(r'class="([^"]*)"', html):
        (cls_in if inside(m.start()) else cls_out).update(m.group(1).split())
    chrome = cls_out - cls_in
    ICON = {'ms'}  # 图标字号不是文字字号

    # <style> 块：出处 = 选择器
    for sm in re.finditer(r'<style>(.*?)</style>', html, flags=re.S):
        for rule in re.finditer(r'([^{}]+)\{([^{}]*)\}', sm.group(1)):
            # 逗号分隔的选择器里，至少有一个的 class 全部出现在手机框里才算（只要求「有交集」会把
            # .ph .ph-in、.scroll.p 这类同名 class 的无关基础样式也算进来，2026-11-13 改）
            parts = [p for p in rule.group(1).split(',') if p.strip()]
            hit = [p for p in parts if (c := set(re.findall(r'\.([A-Za-z0-9_-]+)', p))) and c <= cls_in]
            sel_cls = set(re.findall(r'\.([A-Za-z0-9_-]+)', rule.group(1)))
            if not hit or (sel_cls & chrome) or (sel_cls & ICON):
                continue
            sel = re.sub(r'/\*.*?\*/', '', hit[0], flags=re.S).strip()[-40:]
            for decl in rule.group(2).split(';'):
                if ':' not in decl:
                    continue
                prop, val = [x.strip() for x in decl.split(':', 1)]
                kind = PROPS.get(prop)
                if kind:
                    for n in numbers(prop, val):
                        used[kind][abs(n)].add(sel)

    # 行内 style：出处 = 屏号
    for im in re.finditer(r'style="([^"]*)"', html):
        if not inside(im.start()):
            continue
        tag_start = html.rfind('<', 0, im.start())
        if re.search(r'class="[^"]*\bms\b', html[tag_start:im.start()]):
            continue
        where = screen_of(html, im.start(), tags) or '(页头)'
        for decl in im.group(1).split(';'):
            if ':' not in decl:
                continue
            prop, val = [x.strip() for x in decl.split(':', 1)]
            kind = PROPS.get(prop)
            if kind:
                for n in numbers(prop, val):
                    used[kind][abs(n)].add(where)

    bad_total = 0
    for kind in ('font-size', 'line-height', 'space'):
        vals = used.get(kind, {})
        allowed = tokens.get(kind, set())
        off = {v: w for v, w in vals.items() if v not in allowed}
        bad_total += len(off)
        print(f'\n## {kind}：共 {len(vals)} 种值，{len(off)} 种不在 token 表里')
        print('   在表里：' + ', '.join(f'{v:g}' for v in sorted(v for v in vals if v in allowed)))
        for v in sorted(off):
            where = sorted(off[v])
            more = f' 等 {len(where)} 处' if len(where) > a.top else ''
            print(f'   ✗ {v:g}  ← ' + ' / '.join(where[:a.top]) + more)

    if 'surface' in tokens:
        hits = audit_surfaces(html, tags, spans, tokens['surface'])
        print(f'\n## 页面底色：{len(hits)} 种不在 surface 表里的底色上放了白色圆角卡片')
        for c, where in sorted(hits.items()):
            where = sorted(where)
            print(f'   ✗ {c} 底 + 白卡  ← ' + ' / '.join(where[:8]) + (f' 等 {len(where)} 屏' if len(where) > 8 else ''))
        if hits:
            print('   线上页面照代码的底色和分隔方式画（多数是白画布 + 通栏浅分隔线）；不许为了「好看」自创浅底 + 白卡。')
    else:
        print('\n（配置的 tokens 行没有 surface=…，跳过页面底色检查。按 config.example.md D 组补上。）')

    if 'fonts.googleapis.com' in html and '@font-face' not in html:
        print('\n⚠️ 稿子依赖在线字体（Google Fonts）且没有内嵌 @font-face：离线截图会退回系统字体，行高、换行不可信。')

    print(f'\n合计 {bad_total} 种值不在 token 表里。每一种都要能在代码里找到出处（写进该屏 frame-cap），找不到就改成 token。')


if __name__ == '__main__':
    main()
