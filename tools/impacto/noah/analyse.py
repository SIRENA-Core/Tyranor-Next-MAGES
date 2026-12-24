"""What the Ghidra decompile of Game_Steam.exe (x64) leaves out, taken from the machine code.

usage: python analyse.py <Game_Steam.exe> <dir with all.c>      (needs: pip install capstone pefile)

Writes next to all.c: sigs.txt (parameters: which are floats, which are on the stack), consts.txt (float constants),
access.txt (width of every access to a global), faccess.txt (the same by function).
"""
import bisect
import collections
import os
import re
import struct
import sys

import capstone
import capstone.x86 as X
import pefile

EXE,DIR=sys.argv[1:3]
pe=pefile.PE(EXE,fast_load=True); img=pe.get_memory_mapped_image(); B=pe.OPTIONAL_HEADER.ImageBase
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.detail=True
CODE_END=0x1400e4000            # the C++ library follows
LO,HI=0x1401b2000,0x141df4000   # .rdata and .data

text=open(os.path.join(DIR,'all.c'),encoding='utf-8').read()
P=dict((m.group(1),m.group(0)) for m in re.finditer(r'// ===== \S+ @ (\w+)\n.*?(?=\n// =====|\Z)',text,re.S))

def funcs():
    """(start, end) of every piece of a function, from .pdata"""
    s=[x for x in pe.sections if x.Name.startswith(b'.pdata')][0]
    for o in range(s.VirtualAddress,s.VirtualAddress+s.Misc_VirtualSize-11,12):
        a,b,u=struct.unpack_from('<III',img,o)
        if a: yield a+B,b+B

def dis(va,n):
    out=[]
    for i in md.disasm(img[va-B:va-B+n*8],va):
        out.append(i)
        if i.mnemonic in('ret','int3') or len(out)>=n: break
    return out

# Signatures the search below does not find: arguments that are only used on some paths.
KNOWN={'140045c30':'int|float|float|float|byte *|uint|uint|float|float|uint',
       '1400443b0':'undefined8|undefined8|undefined8|int|undefined8|undefined8|uint',
       '140046ad0':'undefined8|undefined8|undefined8|int|undefined8|undefined8|undefined8|undefined8|undefined8|uint',
       '140043c00':'byte *|undefined8|undefined8|undefined8|int|uint|int'}

GP=[{'rcx','ecx','cx','cl'},{'rdx','edx','dx','dl'},{'r8','r8d','r8w','r8b'},{'r9','r9d','r9w','r9b'}]
out=[]; fl=0; consts={}
FN=dict(funcs())
def full(a):
    e=FN.get(a)
    if not e: return dis(a,3000)
    while e in FN and '%09x'%e not in P: e=FN[e]
    return list(md.disasm(img[a-B:e-B],a))
def analyse(a,np):
    """-> set of 1-based float params"""
    ins=full(a)
    base={'rsp':0}; seenx=[None]*4; seeng=[None]*4; st={}
    for k,i in enumerate(ins):
        ops=i.operands; ss=i.mnemonic.endswith('ss') or i.mnemonic.endswith('ps') and i.mnemonic!='bps' or i.mnemonic.startswith('cvt')
        # stack parameter loads
        for n,o in enumerate(ops):
            if o.type==X.X86_OP_MEM and o.mem.index==0 and i.reg_name(o.mem.base) in base and i.mnemonic!='lea':
                off=base[i.reg_name(o.mem.base)]+o.mem.disp
                if off>=0x28 and off%8==0 and (n>0 or i.mnemonic in('cmp','test','comiss','ucomiss')):
                    st.setdefault(off//8,[]).append(ss)
        rd,wr=i.regs_access()
        rn={i.reg_name(r) for r in rd}; wn={i.reg_name(r) for r in wr}
        if i.mnemonic in('xorps','pxor') and len(ops)==2 and ops[0].reg==ops[1].reg: rn=set()
        if k<400:
            for p in range(4):
                if seenx[p] is None:
                    if 'xmm%d'%p in rn: seenx[p]='r'
                    elif 'xmm%d'%p in wn: seenx[p]='w'
                if seeng[p] is None:
                    if rn&GP[p] : seeng[p]='r'
                    elif wn&GP[p]: seeng[p]='w'
        if i.mnemonic=='call':
            for p in range(4):
                seenx[p]=seenx[p] or 'w'; seeng[p]=seeng[p] or 'w'
        # rsp tracking (prologue only matters; epilogues repeat)
        if i.mnemonic=='push': base['rsp']-=8
        elif i.mnemonic=='sub' and i.op_str.startswith('rsp,'): base['rsp']-=ops[1].imm
        elif i.mnemonic=='mov' and len(ops)==2 and ops[1].type==X.X86_OP_REG and i.reg_name(ops[1].reg)=='rsp': base[i.reg_name(ops[0].reg)]=base['rsp']
        elif i.mnemonic=='lea' and ops[1].mem.index==0 and i.reg_name(ops[1].mem.base) in('rsp',) and i.reg_name(ops[0].reg) in('rbp','r11','rax'): base[i.reg_name(ops[0].reg)]=base['rsp']+ops[1].mem.disp
        elif i.mnemonic in('add','pop') and ('rsp' in i.op_str and i.mnemonic=='add' or i.mnemonic=='pop'):
            pass
        else:
            for r in list(base):
                if r!='rsp' and r in wn: del base[r]
    r=set()
    for p in range(4):
        if seenx[p]=='r' and seeng[p]!='r': r.add(p+1)
    for q_,v in st.items():
        if all(v): r.add(q_)
    return r
for a,s in P.items():
    va=int(a,16)
    m=re.search(r'^([\w ]+?\**) ?\**(?:FUN_)\w+\(([^)]*)\)',s,re.M|re.S)
    if not m: continue
    ps=[x.strip() for x in re.sub(r'\s+',' ',m[2]).split(',')] if m[2].strip() not in('','void') else []
    if va>=0x1400e4000: continue
    f=analyse(va,len(ps))
    ty=[re.sub(r'\s*param_\d+$','',p) for p in ps]
    n=max([len(ty)]+[x for x in f if x<=len(ty)+1])
    while len(ty)<n: ty.append('undefined8')
    for x in f:
        if x<=len(ty) and '*' not in ty[x-1] and ty[x-1]!='float': ty[x-1]='float'; fl+=1
    if ty and a not in KNOWN: out.append(a+'|'+'|'.join(ty))
# float constants
for a,b in FN.items():
    if a>=0x1400e4000: continue
    for i in md.disasm(img[a-B:b-B],a):
        if 'rip' in i.op_str and (i.mnemonic.endswith('ss') or i.mnemonic.endswith('sd')) :
            o=[o for o in i.operands if o.type==X.X86_OP_MEM]
            if o:
                v=i.address+i.size+o[0].mem.disp
                if 0x1401b2000<=v<0x140206650: consts[v]=8 if i.mnemonic.endswith('sd') else 4
open(os.path.join(DIR,'consts.txt'),'w').write('\n'.join('%x|%d'%x for x in sorted(consts.items())))

out+=[a+'|'+s for a,s in KNOWN.items()]
open(os.path.join(DIR,'sigs.txt'),'w').write('\n'.join(out))

starts=sorted(int(a,16) for a in P)
acc=collections.defaultdict(collections.Counter)
by=collections.defaultdict(lambda: collections.defaultdict(set))
for a,b in funcs():
    if a>=CODE_END: continue
    f=starts[bisect.bisect_right(starts,a)-1]
    for i in md.disasm(img[a-B:b-B],a):
        if i.mnemonic=='lea': continue
        for o in i.operands:
            if o.type!=X.X86_OP_MEM: continue
            r=i.reg_name(o.mem.base) if o.mem.base else ''
            if r=='rip': v=i.address+i.size+o.mem.disp
            elif o.mem.disp>=LO-B: v=B+o.mem.disp
            else: continue
            if not LO<=v<HI: continue
            k='f' if i.mnemonic.endswith('ss') else 'd' if i.mnemonic.endswith('sd') else \
              's' if i.mnemonic in('movsx','movsxd') else 'i'
            acc[v]['%d%s'%(o.size,k)]+=1
            by[f][v].add('%d%s'%(o.size,'f' if k=='f' else 'i'))
open(os.path.join(DIR,'access.txt'),'w').write('\n'.join('%x %s'%(k,' '.join('%s:%d'%x for x in v.most_common()))
                                                         for k,v in sorted(acc.items())))
open(os.path.join(DIR,'faccess.txt'),'w').write('\n'.join('%x %x %s'%(f,v,' '.join(sorted(w))) for f in sorted(by)
                                                          for v,w in sorted(by[f].items())))
print('signatures',len(out),'globals',len(acc))
