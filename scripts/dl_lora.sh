#!/bin/bash
# Usage: dl_lora.sh URL NAME
L="D:/Comfy-Desktop/ComfyUI-Shared/models/loras"
url="$1"; name="$2"
curl -L -sS -m 260 --retry 3 -C - "$url" -o "$L/$name.part" -w "$name http=%{http_code} got=%{size_download} speed=%{speed_download}\n"
ls -la "$L/$name.part" 2>/dev/null | awk '{print "   size now:",$5}'
if [ -f "$L/$name.part" ]; then mv "$L/$name.part" "$L/$name"; fi
