# 덤담이 자동 생성

- `gen_script.py`: GPT로 대본(JSON) 생성 — 말투 가이드·기존 대본·다룬 주제는 `data/`
- `render.py`: 대본 → 1080×1350 슬라이드 (펭귄 포즈 `assets/poses/`, 폰트 `assets/fonts/`)
- `run.py`: 생성 → 렌더 → `out/날짜/`에 저장
- Actions → "덤담이 자동 생성" → Run workflow 로 실행. 결과는 `out/` 폴더와 Artifacts(slides)에.
- 비밀값: `OPENAI_API_KEY`. 모델 바꾸려면 Variables에 `OPENAI_MODEL`.

로컬 테스트: `python render.py samples/sample_gwenchana.json /tmp/out`
