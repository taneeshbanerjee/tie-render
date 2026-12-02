"""Builds the job matrix from queue.txt. Each line: <video folder name> [sid sid ...]  (no sids = every shot).
Shots whose mp4 is already attached to the release are skipped (so a re-run only renders what's missing).
Creates the release 'render-<tag>' (tag = the 2-digit video number) if it doesn't exist."""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
inc = []
for line in open(os.path.join(ROOT, "queue.txt"), encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    parts = line.split("|")
    video = parts[0].strip(); want = parts[1].split() if len(parts) > 1 else []
    tag = video[:2]
    sb = json.load(open(os.path.join(ROOT, "Videos", video, "storyboard", "storybook.json"), encoding="utf-8"))
    sids = [f"{s['id']}{chr(97 + i)}" for s in sb["scenes"] for i in range(len(s["shots"]))]
    if want:
        sids = [s for s in sids if s in want]
    rel = f"render-{tag}"
    if subprocess.run(["gh", "release", "view", rel], capture_output=True).returncode != 0:
        subprocess.run(["gh", "release", "create", rel, "--title", f"Renders for video {tag}", "--notes", video], check=True)
    have = subprocess.run(["gh", "release", "view", rel, "--json", "assets", "-q", ".assets[].name"], capture_output=True, text=True).stdout.split()
    for sid in sids:
        if f"{tag}_{sid}.mp4" not in have:
            inc.append({"video": video, "sid": sid, "tag": tag})
m = json.dumps({"include": inc})
print("shots to render:", len(inc), [x["sid"] for x in inc])
with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
    fh.write("matrix=" + m + chr(10))
    fh.write("count=" + str(len(inc)) + chr(10))
