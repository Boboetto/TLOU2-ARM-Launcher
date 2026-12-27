import sys,re,collections
v=collections.defaultdict(dict); num=lambda t: float(t.replace(",","."))
for l in sys.stdin:
    p=l.split(";")
    if len(p)<5: continue
    m=re.search(r"cortex_(\w+)/(\w+)/",p[2])
    if not m: continue
    try: x=num(p[0])
    except ValueError: continue
    d=v[m[1]]
    if m[2]=="inst_retired": d.setdefault("first",x); d["now"]=x
    elif m[2]=="cycles": d["cycles"]=x; d["share"]=num(p[4])
    elif "stall" in m[2]: d[m[2]+" %"]=x/d["cycles"]*100
    else: d[m[2]]=x/max(1,d["now"])*1000
for c,d in v.items():
    if d.get("cycles"): print(f"{c:5s} time {d['share']:5.1f} %  instr/cycle {d['first']/d['cycles']:.2f} "," ".join(f"{k} {x:.1f}" for k,x in d.items() if k not in ("first","now","cycles","share")))
