#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -f app/start_scanner.py ]; then cd app; fi
export PYTHONUTF8=1
if ! python3 -c 'import sys; assert sys.version_info >= (3,10)' 2>/dev/null; then
 echo "Please install Python 3.10+ with venv, then run again."
 exit 1
fi
if [ ! -f .venv/ready ] || ! cmp -s requirements.txt .venv/ready; then
 python3 -m venv .venv
 .venv/bin/python -m pip install -r requirements.txt
 cp requirements.txt .venv/ready
fi
exec .venv/bin/python start_scanner.py
