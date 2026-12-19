"""Write the current HTTP schema and editable template. Run from the repository root."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "services/api"))

from research_navigator.main import app
from research_navigator.workflow.graph import default

for name, value in (("openapi", app.openapi()), ("workflow", default(False))):
    (root / "contracts" / (name + ".json")).write_text(
        json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    )
