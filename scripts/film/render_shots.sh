#!/bin/bash
# 渲染一组镜头: 关键帧 → 重投影成 4K 片段。可中断, 重跑会接着做。
# bash scripts/film/render_shots.sh 输出目录 "T01 T02 ..." [push]      加 push 时每完成一个镜头就把片段推到仓库的 film 分支
set -u; cd "$(dirname "$0")/../.."; ROOT="$PWD"; OUT="$1"; LIST="$2"; PUSH="${3:-}"; OW=${FW:-3840}; OH=${FH:-2160}; 
mkdir -p "$OUT/keys" "$OUT/clips"; if [ "$(uname)" = Darwin ]; then B=/Applications/Blender.app/Contents/MacOS/Blender; A=-mcpu=native; NT=3; else B=${BLENDER:-/opt/blender/blender}; A=-march=native; NT=$(nproc); fi
cc -O3 $A -o "$OUT/warp" scripts/film/warp.c -lm -lpthread || exit 1
if [ "$PUSH" = push ] && [ ! -d "$OUT/repo/.git" ]; then URL=$(git remote get-url origin); git clone -q --depth 1 --branch film "$URL" "$OUT/repo" 2>/dev/null || { git clone -q --depth 1 "$URL" "$OUT/repo" && git -C "$OUT/repo" checkout -q --orphan film && git -C "$OUT/repo" rm -rfq --cached . && find "$OUT/repo" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +; }; git -C "$OUT/repo" config user.name render; git -C "$OUT/repo" config user.email render@users.noreply.github.com; git -C "$OUT/repo" config commit.gpgsign false; fi
for s in $LIST; do
  p=${s%%:*}; mode=beauty; [ "$s" != "$p" ] && mode=${s#*:}; tag=$p; [ $mode != beauty ] && tag=${p}_$mode; [ -s "$OUT/clips/$tag.mp4" ] && continue
  case $p in T*) f=Tulga.blend;; N*) f=Narra.blend;; H*) f=Halmar.blend;; I*) f=Ichamur.blend;; Z*) f=library/khergit_kit.blend;; esac; t0=$(date +%s)
  case $p in T07|T08|T09|N04|N05|H05|I05) W=${KW:-2304}; H=${KH:-1296}; SPP=${KS:-24};; T06|T10|N06) W=${KW:-2560}; H=${KH:-1440}; SPP=${KS:-20};; *) W=${KW:-2560}; H=${KH:-1440}; SPP=${KS:-16};; esac      # 内景采样多一些
  # 关键帧没渲齐就重试(已完成的会跳过), 仍不齐则保留现场、跳到下一个镜头, 绝不删除
  ok=0; for try in 1 2 3; do
    "$B" -b "$f" -P scripts/film/film.py -- "$OUT/keys" $W $H $([ $mode = beauty ] && echo $SPP || echo 12) $p $mode 2>&1 | grep -aE --line-buffered "^KEY|^DEVICE|^KITSTAGE|^FILMDONE|Error|error:" | tee -a "$OUT/render.log"
    if [ $mode = beauty ]; then d=$(ls -d "$OUT/keys/${p}_"* | grep -v -e _clay -e _wire | head -1); else d=$(ls -d "$OUT/keys/${p}_"*_$mode | head -1); fi
    want=$(wc -l < "$d/keys.txt"); have=$(ls "$d"/k*.z 2>/dev/null | wc -l); [ "$have" -eq "$want" ] && { ok=1; break; }; echo "RETRY $tag 关键帧 $have/$want" | tee -a "$OUT/render.log"; sleep 20
  done
  [ $ok = 1 ] || { echo "FAIL $tag 关键帧不齐, 已保留" | tee -a "$OUT/render.log"; continue; }
  set -o pipefail
  if "$OUT/warp" "$d/keys.txt" "$d/cams.txt" $W $H $OW $OH 4 $NT 2>>"$OUT/render.log" | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s ${OW}x$OH -r 24 -i - -c:v libx265 -x265-params log-level=error -preset medium -crf 13 -pix_fmt yuv420p10le -color_primaries bt709 -color_trc bt709 -colorspace bt709 -vf scale=out_color_matrix=bt709 -tag:v hvc1 "$OUT/clips/$tag.tmp.mp4"; then :; else echo "FAIL $tag 合成失败, 关键帧已保留" | tee -a "$OUT/render.log"; set +o pipefail; continue; fi
  set +o pipefail; n=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$OUT/clips/$tag.tmp.mp4" | tr -dc 0-9); need=$(( $(wc -l < "$d/cams.txt")/4 ))
  [ "${n:-0}" -eq "$need" ] || { echo "FAIL $tag 帧数 ${n:-0}/$need, 关键帧已保留" | tee -a "$OUT/render.log"; continue; }
  mv "$OUT/clips/$tag.tmp.mp4" "$OUT/clips/$tag.mp4"; [ "${KEEP:-1}" = 0 ] && rm -rf "$d"
  echo "SHOT $tag $(( $(date +%s)-t0 )) s $(ls -la "$OUT/clips/$tag.mp4" | awk '{print $5}') B" | tee -a "$OUT/render.log"
  if [ "$PUSH" = push ]; then ( cd "$OUT/repo" && mkdir -p clips && cp "$OUT/clips/$tag.mp4" clips/ && cp "$OUT/render.log" clips/render_$(uname).log && git add clips && git commit -qm "片段 $tag" && for i in 1 2 3; do git push -q origin film && break; git pull -q --rebase origin film; done ) 2>&1 | tail -2; fi
done; echo SHOTSDONE | tee -a "$OUT/render.log"
