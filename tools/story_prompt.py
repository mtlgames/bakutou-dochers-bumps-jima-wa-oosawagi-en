"""The story reviewer's whole prompt on stdout (it can't open files): brief, glossary, synopsis, style, chapter.

    python -X utf8 tools/batches.py chapters
    python -X utf8 tools/story_prompt.py > work/review/story.prompt.md

Then review_agent.py on it, and qa_gate.py verdict on the report.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = ["docs/story-reviewer-brief.md", "glossary.md", "docs/synopsis.md", "docs/style-reference.md",
         "work/qa/story/chapters/01_whole_game.txt"]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for part in PARTS:
        print(f"# File: {part}\n\n{(ROOT / part).read_text(encoding='utf-8')}\n")
