# Sponsor integrations — evidence (measured 19 Dec 2026)
| Sponsor | Role in Dream Catcher | Status | Evidence |
|---|---|---|---|
| Qwen Cloud (`qwen-plus`) | Dream → structured storyboard JSON | **verified** | smoke 1.01s; storyboard 2.5s in full run |
| Qwen Image (`qwen-image-2.1-turbo`) | Paints each scene (4 in parallel) | **verified** | 4 scenes in 5.1–5.8s |
| Qwen Wan (`wan2.2-i2v-flash`) | Animates each painting into a real 5s clip (480P, 30fps) | **verified** | single clip 20s; 4 clips in parallel 37s; motion confirmed by frame diffs |
| Daytona (SDK v0) | Paintings uploaded to sandbox, animated into MP4 with ffmpeg, downloaded | **verified** | render 15.6–20.5s, ~620 KB MP4 |
| Nosana (`qwen/qwen3.8-27b`) | Dream interpretation (parallel) | **verified** | smoke 0.95s; interpretation 4.2–5.6s in full runs |
| Alook | Dev-time agent collaboration | not set up | docs/ALOOK.md |

Full runs (all three): 19.3s direct, 13.0s via web API (qwen 2.61s, daytona 10.36s, nosana 4.2s, parallel). Recorded: `demo_backup/recorded_run.json`.

Image pipeline, "i dreamnt of a flying pig": 32.1s end-to-end via web API (qwen 5.04s, paint 5.78s, daytona 20.53s, nosana 6.06s in parallel).

## Vercel demo

The [production demo](https://dream-catcher-tan.vercel.app) requires Vercel team access on every deployment. Signed-out requests returned HTTP 302 to Vercel sign-in for the home page and HTTP 401 for `POST /api/dream` on both production aliases and the deployment URL. The authenticated home page returned HTTP 200. An authenticated empty JSON object returned HTTP 400.

Vercel lists the Qwen, Daytona and Nosana API keys as production-only secrets. No SSH key is needed. The [public GitHub repository](https://github.com/justcode1234/Daytona-HackSPrint) contains the application and licence.

On 19 Dec 2026, an authenticated production request returned HTTP 200 in 28 seconds including CLI overhead. The response contained four JPEGs, a 505,761-byte MP4 with media and metadata, and a Nosana interpretation. Qwen took 5.79 seconds for the storyboard and 5.48 seconds for the paintings. Daytona rendered the video in 13.28 seconds. Nosana ran in parallel for 5.28 seconds.

## Real-video pipeline (19 Dec 2026, local server)

- "i dreamnt of a flying pig": 86s in the browser UI. Qwen 7.45s, paint 4.89s, Wan 4/4 clips 37.76s, Daytona edit 34.25s, Nosana 4.18s. 18.5s film.
- Marina Bay whale dream: 79.3s via API. Qwen 6.37s, paint 5.85s, Wan 4/4 37.16s, Daytona 29.67s, Nosana 4.05s. 1.99 MB MP4 (recorded backup).
- Motion check: mean pixel change between frames 2s apart inside each scene was 12.5-51.5 (0-255 scale).
