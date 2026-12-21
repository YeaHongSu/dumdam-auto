"""하루 1편: 대본 생성 -> 슬라이드 렌더 -> out/날짜/ 저장 -> 다룬 주제 기록"""
import datetime, json, os, sys
from gen_script import generate
from render import render_episode

ROOT = os.path.dirname(os.path.abspath(__file__))
day = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
out = os.path.join(ROOT, 'out', day.strftime('%Y-%m-%d_%H%M'))
hint = os.environ.get('TOPIC_HINT') or None

ep = generate(hint)
os.makedirs(out, exist_ok=True)
json.dump(ep, open(os.path.join(out, 'episode.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
render_episode(ep, out)
with open(os.path.join(ROOT, 'data/topics_done.txt'), 'a', encoding='utf-8') as f:
    f.write(ep['topic'] + '\n')
print('OUT_DIR=' + os.path.relpath(out, ROOT))
print(ep['topic'], ep.get('model'))
