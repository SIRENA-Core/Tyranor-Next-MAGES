"""scxdis.py check <dir>            reachability check over every .scx
   scxdis.py dump <file> [from to]  listing
Operand formats taken from the handlers of Game_Steam.exe (tables 1401da770/1401da4e0/1401daa80)."""
import struct,sys,os,glob
OPS={0x14:'=',0x15:'*=',0x16:'/=',0x17:'+=',0x18:'-=',0x19:'%=',0x1a:'<<=',0x1b:'>>=',0x1c:'&=',0x1d:'|=',0x1e:'^=',1:'*',2:'/',3:'+',4:'-',5:'%',6:'<<',7:'>>',8:'&',9:'^',10:'|',11:'~',12:'==',13:'!=',14:'<=',15:'>=',16:'<',17:'>',0x20:'++',0x21:'--',0x28:'$W',0x29:'$F',0x2a:'$MR',0x2b:'$LR',0x2c:'$LFR',0x2d:'$T',0x2e:'$DMA',0x2f:'$KEY',0x30:'$KEY2',0x31:'nop1',0x32:'nop2',0x33:'$R'}
class Bad(Exception): pass
def expr(d,p):
    out=[]; s=p
    while True:
        if p>=len(d): raise Bad('eof in expr')
        b=d[p]
        if b==0: return p+1,out
        if b&0x80:
            k=b&0x60
            if k==0: v=b&0x1f; v-=32 if b&0x10 else 0; n=1
            elif k==0x20: v=((b&0x1f)<<8)|d[p+1]; v-=0x2000 if b&0x10 else 0; n=2
            elif k==0x40: v=((b&0x1f)<<16)|(d[p+2]<<8)|d[p+1]; v-=0x200000 if b&0x10 else 0; n=3
            else: v,=struct.unpack_from('<i',d,p+1); n=5
            out.append((0xff,v,0)); p+=n+1
        else:
            if b not in OPS: raise Bad('expr token %02x at %x'%(b,p))
            out.append((b,0,d[p+1])); p+=2
        if len(out)>60: raise Bad('long expr')
def evalstr(toks):
    # precedence climbing like the engine; prefix functions take the following operand
    toks=[list(t) for t in toks]; pos=0
    un={0x28,0x29,0x2a,0x2b,0x2c,0x2d,0x2e,0x33,0x0b}
    two={0x2a,0x2b,0x2c}
    def term():
        nonlocal pos
        if pos>=len(toks): return '?'
        t=toks[pos]; pos+=1
        if t[0]==0xff: return str(t[1])
        if t[0] in(0x2f,0x30,0x31,0x32): return OPS[t[0]]
        if t[0] in un:
            pr=t[2]
            a=sub(pr+1)
            r=OPS[t[0]]+'['+a
            if t[0] in two: r+=','+sub(pr+1)
            return r+']'
        return '?'+OPS.get(t[0],'?')
    def sub(minp):
        nonlocal pos
        l=term()
        while pos<len(toks) and toks[pos][0]!=0xff and toks[pos][0] not in un and toks[pos][2]>=minp:
            t=toks[pos]; pos+=1
            if t[0] in(0x20,0x21): l=l+OPS[t[0]]; continue
            l='('+l+OPS[t[0]]+sub(t[2]+1)+')'
        return l
    r=sub(0)
    while pos<len(toks): r+=' ; '+sub(0)
    return r
N={}
def D(op,name,fmt=''): N[op]=(name,fmt)
# e expr, b byte, L label u16, S string u16, w u16, X far label (preceding expr = buffer)
for op,n,f in [(0,'End',''),(1,'CreateThread','eeX'),(2,'KillThread','e'),(3,'Reset',''),(4,'ScriptLoad','bee'),(5,'Wait','e'),(6,'Halt',''),(7,'Jump','L'),(8,'JumpTable','eT'),(9,'?NOP',None),(0xa,'If','beL'),(0xb,'Call','Lw'),(0xc,'JumpFar','eX'),(0xd,'CallFar','eXw'),(0xe,'Return',''),(0xf,'Loop','Le'),(0x10,'FlagOnJump','beL'),(0x11,'FlagOnWait','be'),(0x12,'SetFlag','e'),(0x13,'ResetFlag','e'),(0x14,'CopyFlag','ee'),(0x15,'KeyOnJump','beeL'),(0x16,'KeyWait','bee'),(0x17,'KeyWaitTimer','beee'),(0x18,'MemberWrite','ee'),(0x19,'ThreadControl','ee'),(0x1a,'GetSelfPointer','e'),(0x1b,'LoadJump','eX'),(0x1c,'Vsync',''),(0x1d,'Test','e'),(0x1e,'ThreadControlStore','b'),(0x1f,'Switch','e'),(0x20,'Case','eL'),(0x21,'BGMplay','*bgm'),(0x22,'BGMstop','b'),(0x23,'SEplay','*se'),(0x24,'SEstop','b'),(0x25,'PadAct','eee'),(0x26,'SSEplay','*sse'),(0x27,'SSEstop',''),(0x28,'CopyThreadWork','eeee'),(0x29,'UPLmenuUI','b'),(0x2a,'Save','b'),(0x2b,'SaveIconLoad','e'),(0x2c,'BGMflag','e'),(0x2d,'UPLxTitle','b'),(0x2e,'Presence','be'),(0x2f,'Achievement','*b1e'),(0x30,'SetPlayer','b'),(0x31,'VoiceTableLoad','e'),(0x32,'SetPadCustom',''),(0x33,'Mwait','ee'),(0x34,'Terminate',''),(0x35,'SignIn','b'),(0x36,'AchievementIcon','b'),(0x37,'VoicePlay','bee'),(0x38,'VoiceStop','be'),(0x39,'VoicePlayWait','b'),(0x3a,'BGMduelPlay','*duel'),(0x3b,'SNDpause','b'),(0x3c,'SEplayWait','b'),(0x3d,'DebugPrint','*dbg'),(0x3e,'ResetSoundAll',''),(0x3f,'SNDloadStop',''),(0x40,'BGMstopWait',''),(0x41,'Unk41','b'),(0x42,'SysMesPos','e'),(0x43,'SystemMes','*sysmes'),(0x44,'SystemMenu','b'),(0x45,'GetNowTime',''),(0x46,'GetSystemStatus','e'),(0x47,'Reboot',''),(0x48,'ReloadScript',''),(0x49,'ReloadScriptMenu','b'),(0x4a,'DebugEditer','b'),(0x4b,'SysSeload','b'),(0x4c,'WaitTime','*b0e'),(0x4d,'SysVoicePlay','be'),(0x4e,'PadActEx','eee'),(0x4f,'DebugSetup','e'),(0x50,'PressStart','bL'),(0x51,'GlobalSysMes','*b0e'),(0x52,'Unk52',''),(0x53,'ControlOnJump','beL'),(0x54,'FlagOnCall','beLw'),(0x55,'FlagOnJumpFar','beeX'),(0x56,'FlagOnCallFar','beeXw'),(0x57,'FlagOnReturn','be'),(0x5e,'LanguageMode','e')]: D((0,op),n,f)
for op,n,f in [(0,'CreateSurf','beee'),(1,'ReleaseSurf','e'),(2,'LoadPic','eee'),(3,'ReleaseSurf','e'),(4,'SurfFill','eeeee'),(5,'Calc','*calc'),(6,'MesViewFlag','*mvf'),(7,'SetMesWinPri','eee'),(8,'MesSync','*messync'),(9,'MesSetID','*mesid'),(0xa,'MesCls','*mescls'),(0xb,'MesVoiceWait',''),(0xc,'Mes','*mes'),(0xd,'MesMain','b'),(0xe,'SetMesModeFormat','eL'),(0xf,'SetNGmoji','SS'),(0x10,'MesRev','b'),(0x11,'MessWindow','*mw'),(0x12,'Sel','*sel'),(0x13,'Select','*select'),(0x14,'SysSel','*syssel'),(0x15,'SysSelect','*sysselect'),(0x20,'SCcapture','e'),(0x21,'SetTextTable','eL'),(0x22,'PlayMovie','*movie'),(0x23,'MovieMain','b'),(0x25,'SetRevMes','*revmes'),(0x27,'MovieU','b')]: D((1,op),n,f)
for op,n,f in [(0,'MSinit','e'),(1,'BGload','ee'),(2,'BGswap','ee'),(3,'BGsetColor','ee'),(4,'BGsetLink','*bglink'),(5,'CHAload','bee'),(6,'CHAswap','ee'),(7,'BGcopy','ee'),(8,'CHAcopy','ee'),(9,'SaveSlot','ee'),(0xa,'nop',''),(0xb,'nop',''),(0xc,'GameInfoInit','b'),(0xd,'CHAmove','*chamove'),(0xe,'ee','ee'),(0xf,'nop',''),(0x10,'BGrelease','e'),(0x11,'CHArelease','e'),(0x12,'nop',''),(0x13,'Option','b'),(0x14,'SystemDataReset','b'),(0x15,'DebugData','b'),(0x16,'GetCharaPause','ee'),(0x17,'BGfadeExpInit','e'),(0x1a,'Help','b'),(0x1b,'1B','b'),(0x1c,'AchievementMenu','b'),(0x1d,'SoundMenu','b'),(0x1e,'nop',''),(0x1f,'Album','b'),(0x20,'MovieMode','b'),(0x21,'ClistInit','b'),(0x22,'AutoSave','*autosave'),(0x23,'SaveMenu','*savemenu'),(0x24,'LoadData','*b0ee'),(0x25,'10:25','b'),(0x27,'SetDic','*setdic'),(0x28,'SetPlayMode','e'),(0x29,'SetEVflag','be'),(0x2a,'SetCutin','beee'),(0x2d,'nop',''),(0x2e,'SetSceneView','e'),(0x2f,'nop',''),(0x30,'BGeffectWave','*wave'),(0x32,'NameID','*b0L'),(0x33,'Tips','*tips'),(0x34,'TitleMenu','b'),(0x36,'BGeffect','b'),(0x37,'Dlsn','*dlsn'),(0x3a,'YesNo','eeeeee'),(0x3c,'FACEload','bee'),(0x3d,'FACErelease','e'),(0x3f,'3F','b')]: D((0x10,op),n,f)
class Ins: __slots__=('addr','op','name','args','next','labels','far','strs','term')
def decode(d,p):
    s=p
    if p+1>=len(d): raise Bad('eof')
    i=Ins(); i.addr=p; i.labels=[]; i.far=[]; i.strs=[]; i.term=False; i.args=[]
    if d[p]==0xfe:
        q,t=expr(d,p+1); i.op='fe'; i.name='SET'; i.args=[evalstr(t)]; i.next=q; return i
    g,o=d[p]&0x7f,d[p+1]
    if d[p]&0x80 or (g,o) not in N or N[(g,o)][1] is None: raise Bad('opcode %02x:%02x at %x'%(d[p],o,p))
    i.op='%02x:%02x'%(g,o); i.name,f=N[(g,o)]; p+=2
    last=[None]
    def E():
        nonlocal p
        p,t=expr(d,p); i.args.append(evalstr(t)); last[0]=t; return t
    def B():
        nonlocal p
        v=d[p]; p+=1; i.args.append('#%d'%v); return v
    def W():
        nonlocal p
        v,=struct.unpack_from('<H',d,p); p+=2; return v
    def run(f):
        for c in f:
            if c=='e': E()
            elif c=='b': B()
            elif c=='L': v=W(); i.labels.append(v); i.args.append('L%d'%v)
            elif c=='T': v=W(); i.labels.append(-1-v); i.args.append('T%d'%v)
            elif c=='X':
                v=W(); t=last[0]; buf=t[0][1] if len(t)==1 and t[0][0]==0xff else None
                i.far.append((buf,v)); i.args.append('far L%d'%v)
            elif c=='w': i.args.append('ret%d'%W())
            elif c=='S': v=W(); i.strs.append(v); i.args.append('S%d'%v)
    def msg(b):
        if b&0x80: E()
        else: run('S')
    if f[:1]!='*': run(f)
    else:
        k=f[1:]
        if k=='bgm':
            b=B(); E(); b==2 and E()
        elif k=='se':
            B(); b=B(); b!=2 and run('ee')
        elif k=='sse':
            b=B(); E(); b==0 and E()
        elif k=='b1e': B()==1 and E()
        elif k=='b0e': B()==0 and E()
        elif k=='b0ee': B()==0 and run('ee')
        elif k=='b0L': B()==0 and run('L')
        elif k=='duel':
            b=B(); b==0 and run('ee'); b in(2,3) and E()
        elif k=='dbg':
            b=B()
            if b==0: E(); E()
            elif b==1:
                q=d.index(0,p); i.args.append(repr(d[p:q])); p=q+1; run('eeee')
        elif k=='sysmes':
            b=B(); x=b&0x7f if b>=0x80 else b
            if x>9: x-=10
            if x in(2,9): E()
            elif x in(3,4): msg(b)
        elif k=='calc':
            b=B(); run({0:'ee',1:'ee',2:'eee',3:'eeee',4:'eeee',5:'eeee',6:'eeee'}.get(b,''))
        elif k=='mvf':
            b=B(); run({0:'ee',1:'eee'}.get(b,''))
        elif k=='messync': B()==10 and E()
        elif k=='mesid':
            b=B()
            if b==0: i.args.append('id%d'%W())
            elif b==1: i.args.append('id%d'%W()); E()
            elif b==2: E()
        elif k=='mescls':
            b=B()
            if b not in(4,5) and not b&1: E()
        elif k=='mes':
            b=B(); b&1 and E(); E(); b&2 and E()
            msg(b)
        elif k=='mw': B() in(5,6,7) and E()
        elif k=='sel':
            b=B()
            if b==0: i.args.append('id%d'%W()); E()
            else:
                msg(b); (b&0x7f)==2 and E()
        elif k=='select': B()==2 and E()
        elif k=='syssel':
            b=B(); b>=2 and msg(b)
        elif k=='sysselect':
            b=B()&15; run({0:'ee',2:'e',3:'e'}.get(b,''))
        elif k=='movie':
            b=B(); run('ee' if b==99 else 'b'); run('ee')
        elif k=='revmes':
            b=B(); x=b&15
            if x in(0,2): msg(b)
            elif x==1: run('ee'); msg(b)
            elif x==3: msg(b); run('eee')
        elif k=='bglink':
            b=B(); run('eeee' if b>=4 else 'eee')
        elif k=='chamove':
            b=B(); run({0:'',1:'eL',2:'e',3:'',4:'ee',5:'eeeeeee'}.get(b,''))
        elif k=='autosave':
            b=B()
            if b in(1,3,2,0,5,20,255): pass
            if b==10: i.args.append('id%d'%W())
        elif k=='savemenu': B() in(0,10) and B()
        elif k=='setdic': B()==1 and E(); E()
        elif k=='wave':
            b=B(); run({1:'eeeee',3:'eeeee',4:'eeeeee',5:'eeeeee',0xb:'eeeee',0xc:'eeeeee'}.get(b,''))
        elif k=='tips': B()==0 and run('TT')
        elif k=='dlsn':
            b=B()
            if b==0: E(); run('S')
            elif b==1: run('ee')
            else:
                if b==0x36: run('S')
                elif b==0x37: E()
                else: run({10:'eeeee',0xb:'eeeee',0xd:'eee',0xe:'eeeeee',0xf:'eeeeee',0x10:'eee',0x11:'eee',0x12:'eeeee',0x13:'eeeee',0x50:'eeeeeeeee',0x51:'eeeeeeeee',0x52:'eeeeeeee',0x53:'eeeeeeee',100:'e'}.get(b,''))
    if i.op in('00:00','00:07','00:0c','00:0e','00:1b','00:08','00:03','00:06','00:47','00:48'): i.term=True
    i.next=p; return i
def load(path):
    d=open(path,'rb').read()
    so,ro=struct.unpack_from('<II',d,4)
    f,=struct.unpack_from('<I',d,12); lab=struct.unpack_from('<%dI'%((f-12)//4),d,12)
    ns=(ro-so)//4; st=struct.unpack_from('<%dI'%ns,d,so); nr=(min(st+(len(d),))-ro)//4 if ns else 0
    rets=struct.unpack_from('<%dI'%max(0,nr),d,ro)
    return d,lab,st,rets,so
def walk(path,extra=()):
    d,lab,st,rets,end=load(path)
    todo=[0]+list(extra); seen={}; errs=[]; far=set(); data=set(); lseen=set()
    work=[(lab[l],'L%d'%l) for l in todo]
    def addl(l,src):
        if l<0:
            data.add(-1-l); return
        if l>=len(lab): errs.append('%s label %d out of range'%(src,l)); return
        if l not in lseen: lseen.add(l); work.append((lab[l],'L%d'%l))
    lseen.update(todo)
    while work:
        p,src=work.pop()
        while p not in seen and p<end:
            try: i=decode(d,p)
            except (Bad,struct.error,IndexError,ValueError) as e: errs.append('%s: %s'%(src,e)); break
            seen[p]=i
            for l in i.labels:
                if i.name in('SetTextTable','SetMesModeFormat','NameID') : data.add(l)
                elif i.name=='CHAmove': data.add(l)
                else: addl(l,hex(p))
            for b,l in i.far: far.add((b,l))
            for s in i.strs:
                if s>=len(st): errs.append('%x string %d/%d'%(p,s,len(st)))
            if i.op=='00:08':
                # table entries until code/next label
                t=lab[-1-i.labels[0]]; nx=min([x for x in lab if x>t]+[end])
                for q in range(t,nx-1,2): addl(struct.unpack_from('<H',d,q)[0],'tbl%x'%t)
            for a in i.args:
                if 'ret' in a[:3]:
                    r=int(a[3:]);
                    if r<len(rets): work.append((rets[r],'ret%d'%r))
            if i.term: break
            p=i.next
    # overlap check
    ad=sorted(seen); ov=[(hex(a),hex(b)) for a,b in zip(ad,ad[1:]) if seen[a].next>b]
    return d,lab,seen,errs,far,data,ov,lseen,end
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1]=='check':
        bad=0;tot=0;cov=0;code=0; unre=0
        for f in sorted(glob.glob(sys.argv[2]+'/*.scx')):
            d=open(f,'rb').read()
            if d[:3]!=b'SC3': print(os.path.basename(f),'not SC3',d[:8]); continue
            lab=load(f)[1]
            if not lab: continue
            # every label is an entry unless referenced as data: first pass finds data labels
            r=walk(f);
            miss=[l for l in range(len(lab)) if l not in r[7] and l not in r[5]]
            r2=walk(f,miss)
            tot+=len(r2[2]); c=sum(i.next-i.addr for i in r2[2].values()); cov+=c; code+=r2[8]-lab[0]
            e1=r[3]+['overlap %s %s'%x for x in r[6][:3]]; e2=r2[3]
            if e1: bad+=1; print(os.path.basename(f),'REACH',e1[:4])
            elif e2: unre+=1; print(os.path.basename(f),'unreferenced-label',len(e2),e2[:2])
        print('ins',tot,'coverage %.2f%%'%(100*cov/code),'files with reachable errors',bad,'only unreferenced',unre)
    else:
        d,lab,seen,errs,far,data,ov,ls,end=walk(sys.argv[2]);
        lab_=load(sys.argv[2])[1]
        r=walk(sys.argv[2],[l for l in range(len(lab_)) if l not in ls and l not in data])
        seen=r[2]; at={}
        for k,x in enumerate(lab_): at.setdefault(x,[]).append(k)
        lo=int(sys.argv[3],16) if len(sys.argv)>3 else 0; hi=int(sys.argv[4],16) if len(sys.argv)>4 else 1<<30
        for a in sorted(seen):
            if lo<=a<=hi:
                if a in at: print(' '.join('L%d'%k for k in at[a])+':')
                i=seen[a]; print('  %05x %s %s %s'%(a,i.op,i.name,', '.join(i.args)))
