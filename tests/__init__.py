import os, sys
from pathlib import Path

# Run the tests against src/ without installing: python -m unittest discover -s tests -t .
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
