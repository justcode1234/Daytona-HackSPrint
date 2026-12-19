# Sponsor integrations — evidence (measured 19 Dec 2026)
| Sponsor | Role in Dream Catcher | Status | Evidence |
|---|---|---|---|
| Qwen Cloud (`qwen-plus`) | Dream → structured storyboard JSON | **verified** | smoke 1.01s; storyboard 2.5s in full run |
| Qwen Image (`qwen-image-2.1-turbo`) | Paints each scene (4 in parallel) | **verified** | 4 scenes in 5.1–5.8s |
| Daytona (SDK v0) | Paintings uploaded to sandbox, animated into MP4 with ffmpeg, downloaded | **verified** | render 15.6–20.5s, ~620 KB MP4 |
| Nosana (`qwen/qwen3.8-27b`) | Dream interpretation (parallel) | **verified** | smoke 0.95s; interpretation 4.2–5.6s in full runs |
| Alook | Dev-time agent collaboration | not set up | docs/ALOOK.md |

Full runs (all three): 19.3s direct, 13.0s via web API (qwen 2.61s, daytona 10.36s, nosana 4.2s, parallel). Recorded: `demo_backup/recorded_run.json`.

Image pipeline, "i dreamnt of a flying pig": 32.1s end-to-end via web API (qwen 5.04s, paint 5.78s, daytona 20.53s, nosana 6.06s in parallel).
