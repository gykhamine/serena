"""__main__ — point d'entrée `python -m gykhamine_studio.app`.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import sys

from .core import GykhamineStudioApp


if __name__ == "__main__":
    app = GykhamineStudioApp()
    sys.exit(app.run(sys.argv))
