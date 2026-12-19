# Sponsor integrations — evidence (measured 19 Dec 2026)
| Sponsor | Role in Dream Catcher | Status | Evidence |
|---|---|---|---|
| Qwen Cloud (`qwen-plus`) | Dream → structured storyboard JSON | **verified** | smoke 1.01s; storyboard 2.5s in full run |
| Daytona (SDK v0) | Sandbox installs deps + renders MP4 with ffmpeg | **verified** | smoke 11.35s; render 18.2s, 499 KB MP4 |
| Nosana (`qwen/qwen3.8-27b`) | Dream interpretation (parallel) | **verified** | smoke 0.95s; interpretation 4.2–5.6s in full runs |
| Alook | Dev-time agent collaboration | not set up | docs/ALOOK.md |

Full runs (all three): 19.3s direct, 13.0s via web API (qwen 2.61s, daytona 10.36s, nosana 4.2s, parallel). Recorded: `demo_backup/recorded_run.json`.
