# Known issues
- `gh` CLI not installed: create the GitHub repo in the browser, then `git remote add origin … && git push`.
- Daytona: we use the `v0` namespace (matches docs site + workshop). SDK 2.17 marks `v2` as current; v2 needs a registered image.
- Nosana only lists models while a GPU serves them; set NOSANA_MODEL if auto-discovery picks the wrong one.
- MIT +5% bonus and GitHub submission requirement are unconfirmed.
- Nosana has no image endpoint, so images come from Qwen Image instead of Stable Diffusion on Nosana. Motion is camera moves over still paintings, not true generative video.
- Each render creates a fresh Daytona sandbox and pip-installs deps (~18s).
- One transient 502 seen on a web request; immediate retry succeeded. Retry in the demo if it happens.
