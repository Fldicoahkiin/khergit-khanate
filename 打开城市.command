#!/bin/bash
# 双击运行(macOS): 选一座城, 在 Blender 里以渲染效果打开
cd "$(dirname "$0")"; B=/Applications/Blender.app/Contents/MacOS/Blender
[ -x "$B" ] || { echo "没有找到 Blender，请先安装 4.5 LTS：https://www.blender.org/download/lts/4-5/"; read -r; exit 1; }
echo "1) 图尔加  2) 纳拉  3) 哈尔玛  4) 伊查穆尔"; read -r -p "打开哪座城？[1] " n
case "${n:-1}" in 2) f=Narra;; 3) f=Halmar;; 4) f=Ichamur;; *) f=Tulga;; esac
echo "正在打开，第一次载入要等一两分钟……"; "$B" "$f.blend" --python scripts/open_rendered.py
