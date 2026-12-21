"""GPT로 덤담이 새 에피소드 대본(JSON) 생성"""
import json, os, re, sys, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.abspath(__file__))
API_KEY = os.environ['OPENAI_API_KEY']
MODELS = [m for m in [os.environ.get('OPENAI_MODEL')] if m] + ['gpt-5.1', 'gpt-5', 'gpt-4.1', 'gpt-4o']

POSES = {
    'smug': '덤덤한 무표정, 앉아 있음 (기본)', 'phone': '앉아서 폰 봄, 시큰둥', 'think': '턱 괴고 고민',
    'hmm': '손으로 입 가리고 의심/고민, 볼 빨강', 'bed_phone': '침대에 누워 폰', 'lie_chin': '누워서 뒹굴, 귀찮음',
    'flat': '바닥에 엎드려 축 늘어짐', 'laptop': '책상에서 노트북 일함', 'two_phone': '폰 보는 덤담이 옆에 친구 펭귄',
    'happy': '눈웃음 앉아 있음', 'happy_wave': '웃으며 손 흔듦', 'cheer': '두 팔 들고 신남',
    'excited': '입 벌리고 놀라며 신남', 'heart': '하트 안고 있음 (연애/좋아함)', 'shy': '볼 빨개져서 부끄러움',
    'arms_crossed': '팔짱 끼고 입 꾹 (못 하는 말/자존심)', 'annoyed': '머리 짚고 짜증', 'crying': '울음',
    'nervous': '땀 흘리며 종이 들고 당황', 'shrug': '양팔 벌리고 몰라', 'shush': '쉿 손가락',
    'sleepy': '눈 감고 졸림', 'running': '가방 메고 뛰어감 (지각)', 'beer': '맥주잔 들고 웃음 (술자리)',
    'headphone': '헤드폰 끼고 음악', 'money': '돈다발 들고 있음', 'gift': '선물 상자 들고 있음',
    'with_ribbon': '덤담이(왼쪽, 무표정)와 리본 펭귄(오른쪽, 웃음) 나란히', 'ribbon_with': '리본 펭귄(왼쪽, 웃음)과 덤담이(오른쪽) 나란히',
}

SCHEMA = """출력은 JSON 하나만. 형식:
{
  "topic": "주제 한 줄",
  "format": "narrative" 또는 "list",
  "caption_title": "캡션 첫 줄 (질문형, 끝에 ㅎ/ㅋ/.. 가능)",
  "slides": [
    {"type":"cover","title":["ISTP의","○○"],"pose":"포즈"},
    {"type":"bubble","text":["말풍선 1줄","말풍선 2줄"],"pose":"포즈","say":"펭귄 옆 작은 대사(선택)"},
    {"type":"big","text":["큰 글씨 1줄","2줄","(최대 3줄)"],"sub":"(회색 괄호 자폭, 선택)","pose":"포즈","say":"선택"},
    {"type":"item","head":"1. 짧은 제목","text":["설명 1줄","2줄"],"sub":"(선택)","pose":"포즈","say":"선택"}
  ],
  "cta": ["여러분은 ○○","편인가요?"]
}
규칙:
- slides는 표지 포함 5~7장. 고정 아웃트로/CTA 장은 자동으로 붙으니 넣지 말 것.
- narrative: cover → bubble(통념) → bubble(질문 "~냐고요?") → big(반전 답) → bubble 1~2장(보충/펀치라인).
- list: cover → bubble(도입) → item 3개 → bubble(결론 "이처럼, ~").
- 한 줄은 공백 포함 17자 이내(말풍선), 큰 글씨/설명은 15자 이내. 줄 수: 말풍선 2~3줄, 큰 글씨 2~3줄.
- 표지 title은 2줄, 각 8자 이내.
- say는 12자 이내, 시큰둥하고 짧게. 줄바꿈 \\n 가능(최대 2줄).
- 강조하고 싶은 단어는 big/item의 text 안에서만 **단어** 로 빨간색 표시 가능(편당 최대 1번).
- pose는 아래 목록의 키만 사용. 내용에 맞게 고르고 같은 포즈를 3번 이상 쓰지 말 것.
- 이미 다룬 주제와 겹치거나 비슷한 주제 금지. 실존 인물, 연예인, 브랜드, 밈 사진 언급 금지."""

def call(model, messages):
    body = {'model': model, 'messages': messages, 'response_format': {'type': 'json_object'}}
    req = urllib.request.Request('https://api.openai.com/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())['choices'][0]['message']['content']

def build_messages(hint=None):
    guide = open(os.path.join(ROOT, 'data/style_guide.md'), encoding='utf-8').read()
    corpus = open(os.path.join(ROOT, 'data/corpus.md'), encoding='utf-8').read().split('## 다룬 주제 전체')[0]
    done = open(os.path.join(ROOT, 'data/topics_done.txt'), encoding='utf-8').read()
    poses = '\n'.join(f'- {k}: {v}' for k, v in POSES.items())
    system = ('너는 인스타툰 계정 @istp.dumdam(덤담이)의 대본 작가다. 덤담이는 무심하고 귀찮음 많은 ISTP 펭귄이다.\n'
              '아래 가이드와 실제 게시물 대본을 학습해서, 원작자가 쓴 것처럼 똑같은 말투와 구성으로 새 에피소드를 쓴다.\n\n'
              f'# 말투·포맷 가이드\n{guide}\n\n# 실제 게시물 대본 (좋아요 수 포함)\n{corpus}\n\n'
              f'# 이미 다룬 주제 (금지)\n{done}\n\n# 사용 가능한 포즈\n{poses}\n\n# 출력 형식\n{SCHEMA}')
    user = '새 에피소드 1편을 써줘. 좋아요가 높았던 편처럼, 누구나 겪는 일상 습관이나 오해 해명 주제로.'
    if hint: user += f' 주제 힌트: {hint}'
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]

def validate(ep):
    assert ep['slides'][0]['type'] == 'cover'
    for s in ep['slides']:
        if s.get('pose') not in POSES: s['pose'] = 'smug'
        for k in ('title', 'text'):
            if k in s and isinstance(s[k], str): s[k] = s[k].split('\n')
    if isinstance(ep['cta'], str): ep['cta'] = ep['cta'].split('\n')
    return ep

def generate(hint=None):
    msgs = build_messages(hint)
    last = None
    for model in MODELS:
        for attempt in range(2):
            try:
                ep = validate(json.loads(call(model, msgs)))
                ep['model'] = model
                return ep
            except urllib.error.HTTPError as e:
                last = f'{model}: HTTP {e.code} {e.read()[:300]!r}'
                print(last, file=sys.stderr)
                if e.code in (400, 404): break          # 모델 없음 -> 다음 모델
                if e.code in (401, 429): raise SystemExit(last)  # 키/잔액 문제
            except Exception as e:
                last = f'{model}: {e!r}'; print(last, file=sys.stderr)
    raise SystemExit(f'대본 생성 실패: {last}')

if __name__ == '__main__':
    hint = sys.argv[2] if len(sys.argv) > 2 else None
    ep = generate(hint)
    json.dump(ep, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(ep['topic'], ep.get('model'))
