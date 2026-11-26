# Double-click to run without installing anything (needs Python 3.10+ and Codex CLI).
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from codex_usage.widget import main  # noqa: E402

sys.exit(main(sys.argv[1:]))
