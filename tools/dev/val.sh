#!/bin/bash
# val.sh: validate every shader in the game's cache; prints how many are invalid and why
C=~/.local/share/shadPS4/cache/CUSA10249-arm64
distrobox enter shadps4-dev -- bash -c "cd $C; n=0; bad=0; for f in *.spv; do n=\$((n+1)); e=\$(spirv-val --target-env vulkan1.3 --scalar-block-layout \$f 2>&1 | head -1); [ -n \"\$e\" ] && { bad=\$((bad+1)); echo \"\$f \$e\"; }; done; echo \"\$n shaders, \$bad invalid\"" 2>/dev/null
