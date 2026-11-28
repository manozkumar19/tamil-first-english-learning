"""PyInstaller frozen-binary launcher entrypoint."""

from english_learning.main import main

if __name__ == "__main__":
    raise SystemExit(main())
