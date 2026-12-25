"""Prepare a local, reviewable prompt without uploading anything."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CLOUD = ROOT / "00_云端投喂包"
CONTROL = ROOT / "00-总控方案与数据契约.md"
OPENING = CLOUD / "选题3-开场与方案摘要.md"


def packet(role):
    path, = HERE.glob(role + "-*.md")
    text = path.read_text(encoding="utf-8")
    header, prompt = text.split("```text\n")
    prompt, _ = prompt.split("\n```", 1)
    files = {"M3": [CONTROL], "M4": [CONTROL, OPENING],
             "M5": [CONTROL, OPENING], "M6": [CONTROL, OPENING],
             "M7": [CONTROL]}.get(role, [])
    if files:
        prompt += "\n\n以下是随附参考文本。二进制附件与尚未提供的实际交付件另计。\n"
    for file in files:
        prompt += "\n--- " + file.name + " ---\n" + file.read_text(encoding="utf-8")
    return header.rstrip(), prompt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["M"+str(i) for i in range(1, 8)])
    args = parser.parse_args()
    header, prompt = packet(args.role)
    folder = HERE / "local_packets" / args.role
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "PROMPT.txt").write_text(prompt, encoding="utf-8")
    (folder / "INPUTS.md").write_text(header, encoding="utf-8")
    print(header)
    print("Review PROMPT.txt and INPUTS.md:", folder)
