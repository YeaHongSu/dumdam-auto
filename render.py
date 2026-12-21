"""덤담이 슬라이드 렌더러: episode.json -> 1080x1350 PNG 슬라이드"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
S = 2                      # 2배로 그린 뒤 축소 (안티앨리어싱)
W, H = 1080, 1350
INK = (43, 43, 43)
RED = (231, 68, 71)
GRAY = (119, 119, 119)
DARK = (51, 51, 51)

_fonts = {}
def font(name, size):
    key = (name, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts', name + '.ttf'), size * S)
    return _fonts[key]

_cmaps = {}
def has_glyph(name, ch):
    if name not in _cmaps:
        from fontTools.ttLib import TTFont
        _cmaps[name] = set(TTFont(os.path.join(ROOT, 'assets/fonts', name + '.ttf')).getBestCmap().keys())
    return ord(ch) in _cmaps[name]

def runs(text, name):
    """글리프가 없는 글자는 Gothic A1으로 대체"""
    out, cur, cur_f = [], '', None
    for ch in text:
        f = name if (ch == ' ' or has_glyph(name, ch)) else 'GothicA1-Bold'
        if f != cur_f and cur:
            out.append((cur, cur_f)); cur = ''
        cur_f = f; cur += ch
    if cur: out.append((cur, cur_f))
    return out

def text_w(text, name, size):
    return sum(font(f, size).getlength(t) for t, f in runs(text, name)) / S

def draw_line(d, x, y, text, name, size, fill, anchor='center'):
    """x: 가운데(center) 또는 왼쪽(left) 기준, y: 줄 윗부분"""
    w = text_w(text, name, size)
    cx = x - w / 2 if anchor == 'center' else x
    for t, f in runs(text, name):
        d.text((cx * S, y * S), t, font=font(f, size), fill=fill)
        cx += font(f, size).getlength(t) / S

def draw_rich(d, x, y, parts, name, size, anchor='center'):
    """parts: [(text, color), ...] 한 줄에 색 섞기"""
    total = sum(text_w(t, name, size) for t, _ in parts)
    cx = x - total / 2 if anchor == 'center' else x
    for t, c in parts:
        draw_line(d, cx, y, t, name, size, c, anchor='left')
        cx += text_w(t, name, size)

def fit_size(lines, name, size, max_w, min_size=24):
    while size > min_size and max(text_w(l, name, size) for l in lines) > max_w:
        size -= 2
    return size

def parse_red(line):
    """**빨강** 표기 지원"""
    parts, red = [], False
    for i, seg in enumerate(line.split('**')):
        if seg: parts.append((seg, RED if red else INK))
        red = not red
    return parts

POSES = os.path.join(ROOT, 'assets/poses')
def pose_img(name, h, max_w=760):
    p = os.path.join(POSES, name + '.png')
    if not os.path.exists(p):
        p = os.path.join(POSES, 'smug.png')
    im = Image.open(p).convert('RGBA')
    sc = min(h / im.height, max_w / im.width)
    return im.resize((round(im.width * sc * S), round(im.height * sc * S)), Image.LANCZOS)

def new_canvas():
    im = Image.new('RGB', (W * S, H * S), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle([65 * S, 200 * S, 1015 * S, 1150 * S], outline=INK, width=5 * S)
    wm = '@istp.dumdam'
    draw_line(d, 1012 - text_w(wm, 'GothicA1-Bold', 18), 1160, wm, 'GothicA1-Bold', 18, DARK, anchor='left')
    return im, d

def place_pose(im, name, h, bottom=1112, cx=540):
    p = pose_img(name, h)
    x = round(cx * S - p.width / 2); y = round(bottom * S - p.height)
    im.paste(p, (x, y), p)
    return x / S, y / S, p.width / S, p.height / S

def place_say(d, say, box, size=28):
    if not say: return
    lines = say.split('\n')
    x, y, w, h = box
    tw = max(text_w(l, 'GothicA1-Bold', size) for l in lines)
    sx = x - tw - 18
    sy = y + 30
    if sx < 95:                       # 왼쪽이 좁으면 오른쪽
        if x + w + 18 + tw <= 990:
            sx = x + w + 18
        else:                         # 양쪽 다 좁으면 글자 줄이고 왼쪽
            while size > 20 and x - tw - 18 < 95:
                size -= 2
                tw = max(text_w(l, 'GothicA1-Bold', size) for l in lines)
            sx = max(95, x - tw - 18)
    for i, l in enumerate(lines):
        if '**' in l:
            draw_rich(d, sx, sy + i * size * 1.35, [(t, RED if c == RED else DARK) for t, c in parse_red(l)], 'GothicA1-Bold', size, anchor='left')
        else:
            draw_line(d, sx, sy + i * size * 1.35, l, 'GothicA1-Bold', size, DARK, anchor='left')

def bubble(d, lines):
    cx, cy, rx, ry = 540, 415, 385, 150
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill='white', outline=INK, width=5 * S)
    tail = [(515, 552), (543, 685), (575, 550)]
    d.polygon([(x * S, y * S) for x, y in tail], fill='white')
    d.line([(tail[0][0] * S, tail[0][1] * S), (tail[1][0] * S, tail[1][1] * S), (tail[2][0] * S, tail[2][1] * S)], fill=INK, width=5 * S, joint='curve')
    size = fit_size(lines, 'GothicA1-Bold', 42, 640)
    lh = size * 1.6
    top = cy - (len(lines) * lh) / 2 + (lh - size) / 2 - size * 0.12
    for i, l in enumerate(lines):
        draw_line(d, 540, top + i * lh, l, 'GothicA1-Bold', size, INK)

def body_block(d, lines, sub, top):
    size = fit_size(lines, 'GothicA1-ExtraBold', 52, 860)
    lh = size * 1.7
    for i, l in enumerate(lines):
        draw_rich(d, 540, top + i * lh, parse_red(l), 'GothicA1-ExtraBold', size)
    y = top + len(lines) * lh
    if sub:
        ss = fit_size([sub], 'GothicA1-Bold', 32, 860)
        draw_line(d, 540, y + 4, sub, 'GothicA1-Bold', ss, GRAY)
        y += ss * 1.6
    return y

def render_slide(s):
    im, d = new_canvas()
    t = s['type']
    if t == 'cover':
        lines = s['title']
        size = fit_size(lines, 'Jua', 108 if len(lines) <= 2 else 92, 860)
        lh = size * 1.6
        top = 330 if len(lines) <= 2 else 290
        for i, l in enumerate(lines):
            draw_rich(d, 540, top + i * lh, parse_red(l), 'Jua', size)
        place_pose(im, s.get('pose', 'smug'), 380)
    elif t == 'bubble':
        bubble(d, s['text'])
        box = place_pose(im, s.get('pose', 'smug'), 380)
        place_say(d, s.get('say'), box)
    elif t == 'big':
        end = body_block(d, s['text'], s.get('sub'), 270)
        h = min(360, 1112 - max(end + 40, 700))
        box = place_pose(im, s.get('pose', 'smug'), max(h, 300))
        place_say(d, s.get('say'), box)
    elif t == 'item':
        hs = fit_size([s['head']], 'Jua', 64, 860)
        draw_line(d, 110, 236, s['head'], 'Jua', hs, RED, anchor='left')
        end = body_block(d, s['text'], s.get('sub'), 352)
        h = min(340, 1112 - max(end + 40, 720))
        box = place_pose(im, s.get('pose', 'smug'), max(h, 290))
        place_say(d, s.get('say'), box)
    elif t == 'outro':
        bubble(d, ['앞으로도 재미있고 공감되는', '잇팁 생활 들고 올게요!'])
        box = place_pose(im, 'happy_wave', 380)
        place_say(d, '공감되시면\n**팔로우!!**', box, 26)
    elif t == 'cta':
        draw_rich(d, 540, 152, [('팔로우', RED), ('하면 잇팁의 ', INK), ('비밀 정보', RED), ('를 ', INK), ('매일', RED), (' 얻을 수 있어요!', INK)], 'GothicA1-ExtraBold', 27)
        lines = s['text']
        size = fit_size(lines, 'Jua', 84, 860)
        lh = size * 1.45
        for i, l in enumerate(lines):
            draw_line(d, 540, 320 + i * lh, l, 'Jua', size, INK)
        x, y, w, h = place_pose(im, 'happy', 290)
        draw_line(d, x - 20, y + 40, '좋아요!', 'Jua', 34, RED, anchor='center')
        draw_line(d, 540, y - 50, '댓글!', 'Jua', 34, RED)
        draw_line(d, x + w + 20, y + 40, '팔로우!', 'Jua', 34, RED, anchor='center')
    return im.resize((W, H), Image.LANCZOS)

def render_episode(ep, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    slides = list(ep['slides']) + [{'type': 'outro'}, {'type': 'cta', 'text': ep['cta']}]
    paths = []
    for i, s in enumerate(slides, 1):
        p = os.path.join(out_dir, f'{i:02d}.png')
        render_slide(s).save(p)
        paths.append(p)
    with open(os.path.join(out_dir, 'caption.txt'), 'w', encoding='utf-8') as f:
        f.write(caption(ep))
    return paths

def caption(ep):
    return f"{ep['caption_title']}\n.\n.\n.\n개인적인 성향이니 재미로 봐주세요! 😀\n#잇팁 #istp #mbti #인스타툰"

if __name__ == '__main__':
    ep = json.load(open(sys.argv[1], encoding='utf-8'))
    print(render_episode(ep, sys.argv[2]))
