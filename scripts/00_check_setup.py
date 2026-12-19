"""Report which sponsor settings are present (values are never printed)."""
import shutil
import subprocess
import sys

import _bootstrap  # noqa: F401
from hacksprint import config

if not (config.ROOT / ".env").exists():
    sys.exit("No .env found. Run: copy .env.example .env  and paste your keys.")

print(f"Python {sys.version.split()[0]}")
node = shutil.which("node")
print("Node  ", subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip() if node else "not found (needed for Alook)")
checks = {"Qwen Cloud": ["QWEN_API_KEY"], "Daytona": ["DAYTONA_API_KEY"], "Nosana": ["NOSANA_API_KEY"]}
ok = True
for sponsor, names in checks.items():
    missing = [n for n in names if not config.is_set(n)]
    ok &= not missing
    print(f"  {sponsor:<11} {'ready' if not missing else 'MISSING ' + ', '.join(missing)}")
print(f"  Nosana model: {config.get('NOSANA_MODEL') or '(auto-discover)'}")
print("  Alook       local app: npx @alook/app onboard  (see docs/ALOOK.md)")
sys.exit(0 if ok else 1)
