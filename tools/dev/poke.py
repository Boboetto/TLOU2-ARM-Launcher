"""poke.py <elf address> [byte]: reads, or sets, one byte of the running game (my own test process)"""
import sys,subprocess
p=subprocess.run(['pgrep','-f','^[^ ]*/shadps4 -g '],capture_output=True,text=True).stdout.split()[0]
a=0x400000+int(sys.argv[1],16); f=open(f'/proc/{p}/mem','r+b',0); f.seek(a); old=f.read(1)[0]
if len(sys.argv)>2: f.seek(a); f.write(bytes([int(sys.argv[2],0)])); f.seek(a)
else: f.seek(a)
print(hex(a),old,'->',f.read(1)[0])
