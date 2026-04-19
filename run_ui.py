import os
import sys


def _resource_path(relative_path: str) -> str:
    """
    Get absolute path to bundled resource (works for normal run and PyInstaller).
    """
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def main() -> int:
    app_path = _resource_path("main.py")
    app_dir = os.path.dirname(app_path)
    os.chdir(app_dir)

    bind_address = os.getenv("STREAMLIT_BIND", "0.0.0.0")
    port = os.getenv("STREAMLIT_PORT", "8501")

    # Launch Streamlit server as local web app.
    sys.argv = [
        "streamlit",
        "run",
        app_path,
        "--server.headless",
        "true",
        "--server.address",
        bind_address,
        "--server.port",
        port,
    ]

    from streamlit.web.cli import main as streamlit_main

    return int(streamlit_main())


if __name__ == "__main__":
    raise SystemExit(main())
