#!/bin/zsh
# Çift tıkla: sunucu ve Qwen açılır, cheatsheet tarayıcıda gelir.
cd "$(dirname "$0")"
(sleep 1.5; open "http://127.0.0.1:8777") &
exec python3 sunucu.py
