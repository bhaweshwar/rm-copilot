import os
import runpy
import tempfile
from pathlib import Path

os.environ["MOCK"] = "1"
os.environ["DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
runpy.run_path(str(Path(__file__).resolve().parent.parent / "scripts" /
                   "make_data.py"), run_name="__main__")
