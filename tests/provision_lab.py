"""Initialize an isolated checkout against the private lab cluster using the normal setup path."""
import os
import sys
from pathlib import Path
from unittest.mock import patch
from lab import start
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.environ.setdefault("AIRLINE_STATE_DIR",str(root/"tmp"/"lab-state"))
import setup
def provision():
    credentials=start()
    answers=["127.0.0.1",str(credentials["port"]),"postgres"]
    with patch("builtins.input",side_effect=answers),patch("getpass.getpass",return_value=credentials["password"]):
        setup.main()
if __name__=="__main__":
    provision()
