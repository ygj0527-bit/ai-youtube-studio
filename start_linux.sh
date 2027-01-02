#!/bin/sh
cd "$(dirname "$0")" || exit 1
echo "Linux: configure IK_LOCAL_TTS (see README) for a real local Korean voice."
python3 server.py --engine custom
