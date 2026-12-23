#!/bin/bash
# gbusy.sh: "<ns the GPU worked for the game> <ns now>" from the kernel's counters
P=$(pgrep -f '^[^ ]*/shadps4 -g ' | head -1); [ -z "$P" ] && { echo "0 0"; exit; }
cat /proc/$P/fdinfo/* 2>/dev/null | awk '/^drm-client-id/{id=$2} /^drm-engine-gpu:/{if(!(id in s)){s[id]=$2}} END{t=0; for(i in s)t+=s[i]; printf "%.0f ", t}'; date +%s%N
