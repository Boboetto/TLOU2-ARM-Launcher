# scene.py <log>...: only the lines of the scene (more than 1500 draws): fps, cpu, gpu Mcycles, ms over time
import re,sys
for f in sys.argv[1:]:
    r=[]
    for l in open(f,errors='replace'):
        if '[stats]' not in l: continue
        a=re.search(r'([\d.]+) fps',l); d=re.search(r'draws (\d+)',l); g=re.search(r'gpu ([\d.]+) Mcycles, ([\d.]+) ms',l); c=re.search(r'cpu (\d+)',l)
        if a and d and g and int(d[1])>1500: r.append((float(a[1]),int(c[1]),float(g[1]),float(g[2]),int(d[1])))
    r=r[2:]
    if not r: print(f,'no scene'); continue
    m=[sum(x[i] for x in r)/len(r) for i in range(5)]
    print(f.rsplit('/',1)[-1],len(r),'lines: %.2f fps, cpu %.1f, gpu %.1f Mcycles %.1f ms, draws %.0f'%tuple(m)); print('  ',' '.join('%.0f/%.1f/%.0f'%(x[0],x[2],x[3]) for x in r))
