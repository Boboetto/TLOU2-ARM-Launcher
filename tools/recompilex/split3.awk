BEGIN { isbig["F_1db730"]=1; isbig["F_1ac460"]=1; isbig["F_20fee0"]=1; cur="" }
/^void F_/ { fn=$2; sub(/\(.*/, "", fn); cur = (fn in isbig) ? "B" : "A" }
cur=="" { print > "Part0003a.cpp"; print > "Part0003b.cpp"; next }
{ print > (cur=="A" ? "Part0003a.cpp" : "Part0003b.cpp") }
/^}/ { cur="" }
