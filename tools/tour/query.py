"""Source checkout entry point for the installed two-client verifier."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from dpr.cli.verify import main, parameters, query, verify

if __name__ == "__main__":
    main()
