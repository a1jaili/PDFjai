"""Exit successfully if the pinned runtime dependencies are installed."""
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import sys
try:
    for line in Path(__file__).with_name('requirements.txt').read_text().splitlines():
        if not line.strip() or line.startswith('#'):continue
        package,expected=line.split('==');package=package.split('[')[0]
        if version(package)!=expected:sys.exit(1)
    import pypdf, pypdfium2, PIL, tkinter, cryptography, tkinterdnd2
except (PackageNotFoundError,ImportError):sys.exit(1)
