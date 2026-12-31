"""cmp.py <a.pcm> <b.pcm>: how far two decoded sounds (16 bits) differ"""
import sys,array
a,b=[array.array('h',open(f,'rb').read()) for f in sys.argv[1:3]]; assert len(a)==len(b),(len(a),len(b))
import collections; c=collections.Counter(abs(x-y) for x,y in zip(a,b)); print(len(a),'samples; differences:',dict(sorted(c.items())[:8]),'largest',max(c)); print('loudest',max(max(a),-min(a)))
