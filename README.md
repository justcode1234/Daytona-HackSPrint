# ✦ Dream Catcher

> Describe your dream before it fades — AI agents turn it into a short dream video. Built at Daytona HackSprint Singapore, 19 Dec 2026.

**Why:** dreams vanish within minutes of waking; journaling text loses the feeling. Dream Catcher turns a few sentences into a moving, colour-and-motion visualisation plus an interpretation.

**How it works:** Qwen writes a 4-scene storyboard faithful to your dream → **Qwen Image** paints each scene's first frame → **Qwen Wan** (image-to-video) turns every painting into a real 5-second moving clip, all 4 in parallel → a **Daytona** sandbox receives the clips, decodes, captions, crossfades and encodes them into one ~19s dream film, isolated from your machine → **Nosana**'s open model interprets the dream in parallel. Typical end-to-end time: ~80 seconds.

```bash
python -m dreamcatcher.server   # open http://localhost:8000
```
Recorded backup of a real run: `demo_backup/` (clearly labelled as recorded).

## Sponsors used
| Sponsor | Role | Code |
|---|---|---|
| Daytona | Isolated sandbox that edits the film: installs ffmpeg/numpy/Pillow, decodes 4 clips, captions, crossfades, encodes | `hacksprint/sandbox.py`, `dreamcatcher/renderer.py` |
| Qwen Cloud | Storyboard (`qwen-plus`), scene paintings (`qwen-image-2.1-turbo`), real video clips (`wan2.2-i2v-flash`) | `dreamcatcher/storyboard.py`, `images.py`, `video.py` |
| Nosana | Open model on decentralised GPUs, independent explanation/verification | `hacksprint/llm.py` |
| Alook | Development-time agent team (local app) | `docs/ALOOK.md` |

## Setup
Requires Python 3.10+ (Node 22.12+ for Alook).
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env      # Mac/Linux: cp .env.example .env   — then paste your keys
python scripts/00_check_setup.py
```

## Smoke tests
```bash
python scripts/01_qwen.py
python scripts/02_daytona.py
python scripts/03_nosana.py
python scripts/04_combo.py "What is the 30th Fibonacci number?"
```

## Security
`.env` is git-ignored. Generated code only ever runs inside Daytona sandboxes, which are deleted after each run.

## Credits & licence
Smoke-test flow inspired by the community [hacksprint-sg-starter](https://github.com/TeckTinkerere/hacksprint-sg-starter) (no code copied). Original code is released under the [MIT License](LICENSE).
