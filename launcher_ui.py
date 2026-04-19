import os
import subprocess
import sys


def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    bat_file = os.path.join(root_dir, "scripts", "windows", "start_ui.bat")

    if not os.path.exists(bat_file):
        print(f"Launcher error: file not found -> {bat_file}")
        sys.exit(1)

    # Spawn UI in separate process so launcher can exit immediately.
    subprocess.Popen(["cmd", "/c", bat_file], cwd=root_dir)


if __name__ == "__main__":
    main()
