"""Entry point of the Windows trial package (frozen with PyInstaller).

    sdp-server.exe                      run the engine server on 127.0.0.1:8000
    sdp-server.exe import-aisc FILE     import the AISC Shapes Database v16.0 xlsx
    sdp-server.exe import-arcelormittal FILE
                                        import the ArcelorMittal section catalogue xlsx

Projects are kept in %LOCALAPPDATA%\\SteelDesignPro\\projects.db so that
unzipping a newer package keeps them.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    d = Path(base) / "SteelDesignPro"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _import(kind: str, path: str) -> int:
    src = Path(path)
    if not src.is_file():
        print(f"File not found: {src}")
        return 1
    if kind == "import-aisc":
        import import_aisc_shapes as tool
    else:
        import import_arcelormittal as tool
    tool.main(src)
    print("Done. Restart Steel Design Pro to use the imported sections.")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] in ("import-aisc", "import-arcelormittal"):
        if len(args) != 2:
            print(f"Usage: sdp-server.exe {args[0]} FILE.xlsx")
            return 2
        return _import(args[0], args[1])
    os.environ.setdefault(
        "SDP_DATABASE_URL", f"sqlite:///{(_data_dir() / 'projects.db').as_posix()}"
    )
    import uvicorn
    from app.main import app

    print(
        "Steel Design Pro engine server on http://127.0.0.1:8000 (close this window to stop)"
    )
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
