# merged.sh: checks every compute shader of the cache that covers several groups of the game (run inside the container)
cd ~/.local/share/shadPS4/cache/CUSA10249-arm64; n=0; bad=0
for f in $(find . -name '0x*.spv' -newermt "$1"); do t=$(spirv-dis --no-color --no-header $f 2>/dev/null | grep -m1 LocalSize) || continue; case "$t" in *"LocalSize 16 16 1"*|*"LocalSize 256 1 1"*|*"LocalSize 32 8 1"*|*"LocalSize 16 8 1"*|*"LocalSize 128 1 1"*|*"LocalSize 8 32 1"*) n=$((n+1)); o=$(spirv-val --target-env vulkan1.3 --scalar-block-layout $f 2>&1) || { bad=$((bad+1)); echo "$f $o" | head -2; }; echo "$t" | awk '{print $4,$5,$6}' >> /tmp/merged-ls.$$;; esac; done
echo "$n checked, $bad bad"; sort /tmp/merged-ls.$$ | uniq -c
