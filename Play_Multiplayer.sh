#!/bin/sh
# Multiplayer menu: join a friend, host a game, or play alone.
cd "$(dirname "$0")" || exit 1
ROOT=$(pwd)
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) P=macos-arm64 ;; Darwin-*) P=macos-x64 ;; *) P=linux-x64 ;;
esac
PY="$ROOT/runtime/$P/python/bin/python3"
[ -x "$PY" ] || PY=$(command -v python3 || command -v python)
[ -n "$PY" ] || { echo "Python was not found (the runtime folder is missing)."; exit 1; }
export PYTHONNOUSERSITE=1 PYTHONIOENCODING=utf-8 FK_GAME="$ROOT"
cd launcher && exec "$PY" launcher.py --menu "$@"
