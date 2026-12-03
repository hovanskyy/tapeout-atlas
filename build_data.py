#!/usr/bin/env python3
"""Builds the snapshot TapeOut Atlas shows: every champion circuit of the Proof-of-Design board
(TapeOut and Behemoth processors) with its current owner, read from BNB Chain.

Everything comes straight from the contracts, pinned to one block:
  bestSlot, getMiner, ceCount, totalVerifWeight on the mining contract (who holds each task, cost, depth, size),
  netlist and ownerOf on the circuit contracts, and the BEM price from the PancakeSwap USDT/BEM pool.
The task list is static (tasks.json) because the task bank is frozen on chain.

build() returns the snapshot as a dict; run as a script it writes atlas-data.json.
Standard library only.

Usage: python3 build_data.py"""
import json,os,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))
RPCS=['https://bsc-rpc.publicnode.com','https://bsc-dataseed.binance.org','https://bsc-dataseed1.defibit.io']
UA={'content-type':'application/json','user-agent':'Mozilla/5.0'}
BLOCK='latest'   # set in main() so the whole snapshot is read at one block
def rpc(method,params):
    err=None
    for k in range(3):
        for u in RPCS:
            try:
                r=json.load(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),headers=UA),timeout=40))
                if 'result' in r: return r['result']
                err=r.get('error')
            except Exception as e: err=e
        time.sleep(1)
    raise RuntimeError(err)
def pad(x): return (x[2:] if isinstance(x,str) else '%x'%x).lower().rjust(64,'0')
MC3='0xcA11bde05977b3631167028862bE2a173976CA11'
def multicall(calls):
    n=len(calls); tuples=[]
    for t,d in calls:
        ln=len(d)//2; tuples.append(pad(t)+pad(1)+pad(0x60)+pad(ln)+d+'00'*((32-ln%32)%32))
    offs=[];cur=32*n
    for tp in tuples: offs.append(cur); cur+=len(tp)//2
    h=rpc('eth_call',[{'to':MC3,'data':'0x82ad56cb'+pad(0x20)+pad(n)+''.join(pad(o) for o in offs)+''.join(tuples)},BLOCK])[2:]
    base=128; out=[]
    for i in range(int(h[64:128],16)):
        off=int(h[base+64*i:base+64*(i+1)],16)*2+base
        ok=int(h[off:off+64],16); boff=int(h[off+64:off+128],16)*2+off; ln=int(h[boff:boff+64],16)
        out.append(h[boff+64:boff+64+ln*2] if ok else None)
    return out
_RC=[0x1,0x8082,0x800000000000808A,0x8000000080008000,0x808B,0x80000001,0x8000000080008081,0x8000000000008009,0x8A,0x88,0x80008009,0x8000000A,
     0x8000808B,0x800000000000008B,0x8000000000008089,0x8000000000008003,0x8000000000008002,0x8000000000000080,0x800A,0x800000008000000A,
     0x8000000080008081,0x8000000000008080,0x80000001,0x8000000080008008]
# Keccak-f with every lane in its own variable: the round is written out once, as source, and compiled when the module loads.
# Hashing a circuit id is the hot loop of build_miners.py (one hash per circuit), and loops over lists cost several times more.
def _round_source():
    rho=[0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14]          # by lane x + 5y
    L=['def _f(%s):'%','.join('a%d'%i for i in range(25)),' M=0xFFFFFFFFFFFFFFFF',' for rc in _RC:']
    for x in range(5): L.append('  c%d=%s'%(x,'^'.join('a%d'%(x+5*y) for y in range(5))))
    for x in range(5): L.append('  d%d=c%d^((c%d<<1|c%d>>63)&M)'%(x,(x-1)%5,(x+1)%5,(x+1)%5))
    for i in range(25):
        x,y=i%5,i//5; r=rho[i]; dst=y+5*((2*x+3*y)%5)                                    # lane (x,y) moves to (y, 2x+3y)
        L.append('  v=a%d^d%d; b%d=%s'%(i,x,dst,'(v<<%d|v>>%d)&M'%(r,64-r) if r else 'v'))
    for i in range(25):
        x,y=i%5,i//5; L.append('  a%d=b%d^(~b%d&b%d)'%(i,i,(x+1)%5+5*y,(x+2)%5+5*y))
    L+=['  a0^=rc',' return ['+','.join('a%d'%i for i in range(25))+']']
    return '\n'.join(L)
exec(_round_source())
def keccak256(data):
    """Keccak-256 as used by Ethereum (not SHA3-256), so the script needs nothing outside the standard library."""
    p=bytearray(data); p.append(1); p+=b'\0'*((-len(p))%136); p[-1]|=0x80; a=[0]*25
    for o in range(0,len(p),136):
        for i in range(17): a[i]^=int.from_bytes(p[o+8*i:o+8*i+8],'little')
        a=_f(*a)
    return b''.join(v.to_bytes(8,'little') for v in a[:4])
sel=lambda sig: keccak256(sig.encode())[:4].hex()
MINING='0x7E2E0DC66a3bD9103E69b766afA62d9f7b697b46'
SEL,OWNER=sel('netlist(uint256)'),sel('ownerOf(uint256)')                      # on the circuit contracts
BEST,MINER,CE=sel('bestSlot(uint32,address)'),sel('getMiner(bytes32)'),sel('ceCount(uint32,address)')   # on the mining contract
PROC={'tapeout':('0xb1024b89886B9a34Aa4ff5F31C411D708b20a14C',1,'TapeOut'),'behemoth':('0x1F5Cb4aeaE1807Bf60c3b9C0D8aDBCC14e91f12C',6,'Behemoth')}

BEM_POOL='0x3098d7a051045000d68ec0360753a40c8cabea31'   # PancakeSwap v3 USDT/BEM 1%: token0 USDT (18 decimals), token1 BEM (8)

def parse(hexnet,nIn):
    b=bytes.fromhex(hexnet); i=0; e=[]
    while i<len(b):
        if b[i]==0: e+= [int.from_bytes(b[i+1:i+4],'big'),int.from_bytes(b[i+4:i+7],'big')]; i+=7
        elif b[i]==1: e+= [int.from_bytes(b[i+1:i+4],'big'),-1]; i+=4
        else: raise ValueError('unsupported element type %d'%b[i])
    return e

def batches(calls,size):
    """Run multicalls for the batches in parallel and return the results in order."""
    parts=[calls[i:i+size] for i in range(0,len(calls),size)]
    with ThreadPoolExecutor(max_workers=8) as ex: res=list(ex.map(multicall,parts))
    return [x for r in res for x in r]

def build(log=None):
    say=log or (lambda *a: None)
    global BLOCK
    t0=time.time()
    src=json.load(open(os.path.join(HERE,'tasks.json'),encoding='utf-8')); tasks=src['tasks']; ids=[t['id'] for t in tasks]; nin={t['id']:t['nIn'] for t in tasks}
    n=int(rpc('eth_blockNumber',[]),16)-3; BLOCK=hex(n)          # a few blocks back, so every node already has it
    ts=int(rpc('eth_getBlockByNumber',[BLOCK,False])['timestamp'],16)
    procs=list(PROC.items())
    # 1. who holds each task (bestSlot gives circuit id + 1 and the cost), plus the two protocol-wide numbers
    head=batches([(MINING,BEST+pad(t)+pad(addr)) for key,(addr,P,label) in procs for t in ids]+[(MINING,sel('totalVerifWeight()')),(BEM_POOL,sel('slot0()'))],200)
    total_weight=int(head[-2],16); sq=int(head[-1][:64],16)/2**96; bem_usd=round(1/(sq*sq*10**10),4)
    held={}
    for i,(key,(addr,P,label)) in enumerate(procs):
        best=head[i*len(ids):(i+1)*len(ids)]
        held[key]=[(t,int(h[:64],16)-1,int(h[64:128],16)) for t,h in zip(ids,best) if h and int(h[:64],16)>0]
    # 2. for every champion: the miner record (size, depth, since), the netlist and the current owner of the circuit NFT;
    #    for vacant blocks: how many counterexamples are registered
    calls=[];plan=[]
    for key,(addr,P,label) in procs:
        a=bytes.fromhex(addr[2:])
        for t,cid,c in held[key]:
            calls+=[(MINING,MINER+keccak256(a+cid.to_bytes(32,'big')).hex()),(addr,SEL+pad(cid)),(addr,OWNER+pad(cid))]; plan.append((key,t,cid,c))
    vac=[(key,t,addr) for key,(addr,P,label) in procs for t in ids if t not in {x[0] for x in held[key]}]
    res=batches(calls+[(MINING,CE+pad(t)+pad(addr)) for key,t,addr in vac],60)
    boards={key:dict(P=P,label=label,circuits=addr,slots={},vacant={}) for key,(addr,P,label) in procs}
    for i,(key,t,cid,cost) in enumerate(plan):
        m,net,own=res[3*i:3*i+3]
        w=[int(m[j:j+64],16) for j in range(0,64*22,64)]
        assert w[1]==cid and w[2]==t,(key,t,cid,w[1],w[2])
        e=parse(net[128:128+int(net[64:128],16)*2],nin[t])
        assert len(e)//2==w[3],(key,t,len(e)//2,w[3])
        reg='0x%040x'%w[10]
        # the block belongs to whoever holds the circuit NFT now; the registrant is only who started the miner
        boards[key]['slots'][t]=dict(cid=cid,g=w[3],s=w[4],d=w[5],A=w[6],C=cost,bonus=w[14],since=w[8],reg=reg,own=('0x'+own[-40:]) if own else reg,e=e)
    for (key,t,addr),h in zip(vac,res[len(calls):]): boards[key]['vacant'][t]=dict(ce=int(h,16) if h else 0)
    # search marks, see proofs.json: a block is marked only while its champion still has exactly the recorded size
    proofs=json.load(open(os.path.join(HERE,'proofs.json'),encoding='utf-8'))['tasks']
    for tid,pr in proofs.items():
        for bd in boards.values():
            s=bd['slots'].get(int(tid))
            if s and (s['C']==pr['C'] if 'C' in pr else (s['g']==pr['g'] and s['d']==pr['d'] and s['s']==0)): s['floor']=pr['kind']
    for key,bd in boards.items(): say(key,'held',len(bd['slots']),'elements',sum(s['g'] for s in bd['slots'].values()),'vacant',bd['vacant'])
    say('block',n,'| BEM $%s'%bem_usd,'| total weight',total_weight,'| %.1fs'%(time.time()-t0))
    return dict(meta=dict(block=n,time=time.strftime('%Y-%m-%dT%H:%M:%S.000Z',time.gmtime(ts)),built=int(time.time()),totalVerifWeight=total_weight,
                          emissionPerDay=7200,verifiedShare=0.99,bemUsd=bem_usd),fam=src['fam'],tasks=tasks,boards=boards)

if __name__=='__main__':
    out=build(lambda *a: print(*a,file=sys.stderr))
    path=os.path.join(HERE,'atlas-data.json')
    json.dump(out,open(path,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('written',os.path.getsize(path),'bytes',file=sys.stderr)
