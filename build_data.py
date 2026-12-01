#!/usr/bin/env python3
"""Builds atlas-data.json for TapeOut Atlas: every champion circuit of the Proof-of-Design
board (TapeOut and Behemoth processors) with its current owner, read from BNB Chain.

Everything about the board comes straight from the contracts, pinned to one block:
bestSlot and getMiner on the mining contract (who holds each task, cost, depth, size),
netlist and ownerOf on the circuit contracts. The task list and the total mining weight
come from tapeout.net.

Usage: python3 build_data.py [BEM price in USD]    (standard library only)"""
import json,os,re,sys,time,urllib.request
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'atlas-data.json')
RPCS=['https://bsc-rpc.publicnode.com','https://bsc-dataseed.binance.org','https://bsc-dataseed1.defibit.io']
UA={'content-type':'application/json','user-agent':'Mozilla/5.0'}
def get(url,hdr=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(url,headers=dict(UA,**(hdr or {}))),timeout=40))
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
_ROT=[[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
def keccak256(data):
    """Keccak-256 as used by Ethereum (not SHA3-256), so the script needs nothing outside the standard library."""
    M=(1<<64)-1; rol=lambda v,n:((v<<n)|(v>>(64-n)))&M if n else v
    s=[[0]*5 for _ in range(5)]; p=bytearray(data); p.append(1); p+=b'\0'*((-len(p))%136); p[-1]|=0x80
    for o in range(0,len(p),136):
        for i in range(17): s[i%5][i//5]^=int.from_bytes(p[o+8*i:o+8*i+8],'little')
        for rc in _RC:
            c=[s[x][0]^s[x][1]^s[x][2]^s[x][3]^s[x][4] for x in range(5)]
            d=[c[(x-1)%5]^rol(c[(x+1)%5],1) for x in range(5)]
            s=[[s[x][y]^d[x] for y in range(5)] for x in range(5)]
            t=[[0]*5 for _ in range(5)]
            for x in range(5):
                for y in range(5): t[y][(2*x+3*y)%5]=rol(s[x][y],_ROT[x][y])
            s=[[t[x][y]^((~t[(x+1)%5][y])&t[(x+2)%5][y]) for y in range(5)] for x in range(5)]
            s[0][0]^=rc
    return b''.join(s[i][0].to_bytes(8,'little') for i in range(4))
sel=lambda sig: keccak256(sig.encode())[:4].hex()
MINING='0x7E2E0DC66a3bD9103E69b766afA62d9f7b697b46'
SEL,OWNER=sel('netlist(uint256)'),sel('ownerOf(uint256)')                      # on the circuit contracts
BEST,MINER,CE=sel('bestSlot(uint32,address)'),sel('getMiner(bytes32)'),sel('ceCount(uint32,address)')   # on the mining contract
PROC={'tapeout':('0xb1024b89886B9a34Aa4ff5F31C411D708b20a14C',1,'TapeOut'),'behemoth':('0x1F5Cb4aeaE1807Bf60c3b9C0D8aDBCC14e91f12C',6,'Behemoth')}

# ---------- English names ----------
RULES=[(r'^与门 AND$','AND gate'),(r'^或门 OR$','OR gate'),(r'^异或门 XOR$','XOR gate'),(r'^与非门 NAND$','NAND gate'),(r'^蕴含 A→B$','Implication A→B'),
(r'^差集 A且非B$','A AND NOT B'),(r'^或非门 NOR$','NOR gate'),(r'^同或门 XNOR$','XNOR gate'),(r'^三输入与 AND3$','3-input AND'),(r'^三输入奇校验 XOR3$','3-input parity'),
(r'^多数表决 MAJ3$','Majority of 3'),(r'^二选一 MUX2$','2:1 mux'),(r'^四选一 MUX4$','4:1 mux'),(r'^八选一 MUX8$','8:1 mux'),(r'^十六选一 MUX16$','16:1 mux'),
(r'^四输入偶校验$','4-input even parity'),(r'^恰好两个 1（4 位）$','Exactly two 1s (4-bit)'),(r'^八输入奇校验$','8-input odd parity'),(r'^八位全零检测$','8-bit all-zero detect'),
(r'^半加器$','Half adder'),(r'^全加器$','Full adder'),(r'^全减器$','Full subtractor'),(r'^(\d+)-(\d+) 译码器$',r'\1-to-\2 decoder'),(r'^(\d+)-(\d+) 优先编码器$',r'\1-to-\2 priority encoder'),
(r'^(\d+) 位比较器（<,=,>）$',r'\1-bit comparator'),(r'^(\d+) 位相等判定$',r'\1-bit equality'),(r'^(\d+) 位大于判定$',r'\1-bit greater-than'),
(r'^(\d+) 位加法器（带 cin）$',r'\1-bit adder with carry-in'),(r'^(\d+) 位加法器（无 cin）$',r'\1-bit adder'),(r'^(\d+) 位减法器（带借位）$',r'\1-bit subtractor'),
(r'^4 位加减法器（op 选择）$','4-bit adder/subtractor'),(r'^(\d+) 位二进制补码$',r"\1-bit two's complement"),(r'^(\d+) 位绝对值（有符号）$',r'\1-bit absolute value'),
(r'^(\d+) 位加一（带进位输出）$',r'\1-bit incrementer'),(r'^3 位加一（模 8）$','3-bit incrementer (mod 8)'),(r'^(\d+) 位 1 的个数$',r'\1-bit popcount'),
(r'^(\d+) 位前导零计数$',r'\1-bit leading-zero count'),(r'^(\d+) 位尾随零计数$',r'\1-bit trailing-zero count'),(r'^(\d+) 位桶形左移$',r'\1-bit barrel shift left'),
(r'^(\d+) 位桶形右移$',r'\1-bit barrel shift right'),(r'^(\d+) 位循环右移$',r'\1-bit rotate right'),(r'^(\d+) 位循环左移$',r'\1-bit rotate left'),
(r'^(\d+) 位二进制转格雷码$',r'\1-bit binary to Gray'),(r'^(\d+) 位格雷码转二进制$',r'\1-bit Gray to binary'),(r'^BCD 加一$','BCD incrementer'),(r'^七段数码管译码$','7-segment decoder'),
(r'^(\d+)×(\d+) 乘法器$',r'\1×\2 multiplier'),(r'^(\d+) 位平方$',r'\1-bit square'),(r'^(\d+) 位立方$',r'\1-bit cube'),(r'^(\d+) 位除以 (\d+)（商）$',r'\1-bit divide by \2'),
(r'^(\d+) 位模 (\d+)$',r'\1-bit modulo \2'),(r'^(\d+) 位乘以 (\d+)$',r'\1-bit multiply by \2'),(r'^(\d+) 位取大 MAX$',r'\1-bit MAX'),(r'^(\d+) 位取小 MIN$',r'\1-bit MIN'),
(r'^汉明 \(7,4\) 编码$','Hamming (7,4) encoder'),(r'^8 位奇偶生成（附加校验位）$','8-bit parity generator'),(r'^(CRC-\d+ \(.*\))$',r'\1'),(r'^4 位 ALU（加/减/与/或）$','4-bit ALU (add/sub/and/or)'),
(r'^(\d+) 位是否 2 的幂$',r'\1-bit power-of-two detect'),(r'^(\d+) 位饱和加法$',r'\1-bit saturating add'),(r'^(\d+) 位饱和减法$',r'\1-bit saturating subtract'),
(r'^T 触发器（翻转）$','T flip-flop'),(r'^二分频$','Divide-by-2'),(r'^二分频方波$','Divide-by-2 square wave'),(r'^三分频$','Divide-by-3'),(r'^(\d+) 分频$',r'Divide-by-\1'),
(r'^上升沿检测$','Rising-edge detector'),(r'^下降沿检测$','Falling-edge detector'),(r'^双边沿检测$','Dual-edge detector'),(r'^(\d+) 位计数器（带使能）$',r'\1-bit counter with enable'),
(r'^(\d+) 位移位寄存器$',r'\1-bit shift register'),(r'^(\d+) 位右移寄存器$',r'\1-bit right-shift register'),(r'^序列检测 (\d+)$',r'Sequence detector \1'),(r'^4 位累加器$','4-bit accumulator'),
(r'^串行加法器（逐位）$','Serial adder'),(r'^串行减法器（逐位）$','Serial subtractor'),(r'^(\d+) 位自由计数器$',r'\1-bit free-running counter'),(r'^(\d+) 位约翰逊计数器$',r'\1-bit Johnson counter'),
(r'^4 位环形计数器$','4-bit ring counter'),(r'^8 位环形计数器（独热循环）$','8-bit one-hot ring counter'),(r'^4 位 LFSR 序列发生器$','4-bit LFSR'),(r'^4 位格雷码序列发生器$','4-bit Gray-code sequencer'),
(r'^16 位 \+ 8 位加法$','16-bit + 8-bit adder'),(r'^模 (\d+) 计数器.*$',r'Mod-\1 counter'),(r'^固定序列发生器 (\d+)$',r'Sequence generator \1'),
(r'^(\d+) 位按位与 AND$',r'\1-bit bitwise AND'),(r'^(\d+) 位按位或 OR$',r'\1-bit bitwise OR'),(r'^(\d+) 位按位异或 XOR$',r'\1-bit bitwise XOR'),(r'^(\d+) 位按位同或 XNOR$',r'\1-bit bitwise XNOR'),
(r'^(\d+) 位按位与非 NAND$',r'\1-bit bitwise NAND'),(r'^(\d+) 位按位或非 NOR$',r'\1-bit bitwise NOR'),(r'^(\d+) 位奇校验$',r'\1-bit odd parity'),
(r'^(\d+) 位二选一（整字）$',r'\1-bit 2:1 word mux'),(r'^(\d+) 位四选一（整字）$',r'\1-bit 4:1 word mux'),(r'^(\d+) 位恰好 (\d+) 个 1$',r'\1-bit exactly \2 ones'),
(r'^4 位全 1 检测$','4-bit all-ones detect'),(r'^3 个 2 位数取中位$','Median of three 2-bit numbers'),(r'^两个 3 位数排序（小,大）$','Sort two 3-bit numbers'),
(r'^交通灯状态机（红4黄1绿3）$','Traffic-light state machine'),(r'^PWM 占空比 (\d+)/(\d+)$',r'PWM \1/\2 duty'),(r'^4 位加常数 (\d+)$',r'4-bit add constant \1'),
(r'^4 位大于 5$','4-bit greater than 5'),(r'^4 位小于 10$','4-bit less than 10'),(r'^4 位整数平方根（下取整）$','4-bit integer square root'),(r'^(\d+) 位 log2（下取整）$',r'\1-bit floor log2'),
(r'^(\d+) 位多数表决$',r'\1-input majority'),(r'^(\d+) 位平均（下取整）$',r'\1-bit average'),(r'^4 位条件交换（大在前）$','4-bit compare-and-swap'),
(r'^两位 BCD 转二进制$','2-digit BCD to binary'),(r'^4 位二进制转 BCD$','4-bit binary to BCD'),(r'^格雷码加一（4 位）$','4-bit Gray-code incrementer'),
(r'^8 位高低字节相等$','8-bit halves equal'),(r'^4 位与 8 位拼接进位加$','8-bit + 4-bit adder'),(r'^计数到 (\d+) 出脉冲$',r'Pulse every \1 counts')]
def en(zh):
    for pat,rep in RULES:
        if re.match(pat,zh): return re.sub(pat,rep,zh)
    return None
FAM=['Logic & parity','Select & decode','Compare & sort','Add & subtract','Multiply & divide','Count & shift','Codes & checks','Counters & dividers','Registers & state machines']
def family(e,kind):
    s=e.lower()
    if kind=='seq':
        return 7 if re.search(r'counter|divide-by|pwm|pulse|flip-flop|square wave|lfsr|sequencer|sequence generator',s) else 8
    if re.search(r'multipl|square|cube|divide|modulo|log2|alu',s): return 4
    if re.search(r'mux|decoder|encoder|7-segment',s): return 1
    if re.search(r'compar|equal|greater|less than|max|min|sort|median|swap|detect|exactly',s): return 2
    if re.search(r'adder|subtract|increment|complement|absolute|saturating|add constant|average',s): return 3
    if re.search(r'popcount|zero count|shift|rotate',s): return 5
    if re.search(r'gray|bcd|hamming|crc|parity generator',s): return 6
    return 0

def parse(hexnet,nIn):
    b=bytes.fromhex(hexnet); i=0; e=[]
    while i<len(b):
        if b[i]==0: e+= [int.from_bytes(b[i+1:i+4],'big'),int.from_bytes(b[i+4:i+7],'big')]; i+=7
        elif b[i]==1: e+= [int.from_bytes(b[i+1:i+4],'big'),-1]; i+=4
        else: raise ValueError('unsupported element type %d'%b[i])
    return e

def main():
    stats=get('https://tapeout.net/pod/pod-stats.json',{'origin':'https://tapeout.net'})
    tmpl={r['taskId']:r for r in get('https://tapeout.net/pod/pod-templates.json',{'origin':'https://tapeout.net'})['rows']}
    global BLOCK
    n=int(rpc('eth_blockNumber',[]),16)-3; BLOCK=hex(n)          # a few blocks back, so every node already has it
    ts=int(rpc('eth_getBlockByNumber',[BLOCK,False])['timestamp'],16)
    snap=(n,time.strftime('%Y-%m-%dT%H:%M:%S.000Z',time.gmtime(ts)))
    boards={}; ids=sorted(tmpl)
    for key,(addr,P,label) in PROC.items():
        # who holds each task: bestSlot gives (circuit id + 1, cost); getMiner gives the champion's size and history
        best=[]
        for i in range(0,len(ids),200): best+=multicall([(MINING,BEST+pad(t)+pad(addr)) for t in ids[i:i+200]])
        held=[(t,int(h[:64],16)-1,int(h[64:128],16)) for t,h in zip(ids,best) if h and int(h[:64],16)>0]
        miners=[]
        for i in range(0,len(held),120): miners+=multicall([(MINING,MINER+keccak256(bytes.fromhex(addr[2:])+cid.to_bytes(32,'big')).hex()) for t,cid,c in held[i:i+120]])
        rows=[]
        for (t,cid,cost),h in zip(held,miners):
            w=[int(h[i:i+64],16) for i in range(0,64*22,64)]
            assert w[1]==cid and w[2]==t,(key,t,cid,w[1],w[2])
            rows.append(dict(taskId=t,circuitId=cid,cost=cost,gateCount=w[3],stateCount=w[4],depth=w[5],area=w[6],since=w[8],registrant='0x%040x'%w[10],bonus=w[14],nIn=tmpl[t]['nIn']))
        nets=[];owners=[]
        for i in range(0,len(rows),90): nets+=multicall([(addr,SEL+pad(int(r['circuitId']))) for r in rows[i:i+90]])
        # the slot belongs to whoever holds the circuit NFT now; the registrant is only who started the miner
        for i in range(0,len(rows),200): owners+=multicall([(addr,OWNER+pad(int(r['circuitId']))) for r in rows[i:i+200]])
        slots={}
        for (r,h),o in zip(zip(rows,nets),owners):
            ln=int(h[64:128],16); e=parse(h[128:128+ln*2],r['nIn'])
            assert len(e)//2==int(r['gateCount']),(key,r['taskId'],len(e)//2,r['gateCount'])
            slots[r['taskId']]=dict(cid=int(r['circuitId']),g=int(r['gateCount']),s=int(r['stateCount']),d=int(r['depth']),A=int(r['area']),C=int(r['cost']),
                bonus=int(r['bonus']),since=int(r['since']),reg=r['registrant'],own=('0x'+o[-40:]) if o else r['registrant'],e=e)
        # blocks nobody holds on this processor, with the number of counterexamples registered for the task there
        vac=[t for t in sorted(tmpl) if t not in slots]; vacant={}
        if vac:
            for t,h in zip(vac,multicall([(MINING,CE+pad(t)+pad(addr)) for t in vac])): vacant[t]=dict(ce=int(h,16) if h else 0)
        boards[key]=dict(P=P,label=label,circuits=addr,slots=slots,vacant=vacant)
        print(key,'slots',len(slots),'elements',sum(s['g'] for s in slots.values()),'vacant',vacant,file=sys.stderr)
    tasks=[];bad=[]
    for tid in sorted(tmpl):
        t=tmpl[tid]; e=en(t['name'])
        if not e or re.search(r'[一-鿿]',e): bad.append((tid,t['name'])); e=e or t['name']
        tasks.append(dict(id=tid,zh=t['name'],en=e,fam=family(e,t['kind']),kind=t['kind'],nIn=t['nIn'],nOut=t['nOut'],cyc=t['cycles'],refG=t['gates'],refC=int(t['cost'])))
    if bad: print('UNTRANSLATED',bad,file=sys.stderr)
    # search marks, see proofs.json: a block is marked only while its champion still has exactly the recorded size
    proofs=json.load(open(os.path.join(os.path.dirname(OUT),'proofs.json'),encoding='utf-8'))['tasks']
    for tid,pr in proofs.items():
        for bd in boards.values():
            s=bd['slots'].get(int(tid))
            if s and (s['C']==pr['C'] if 'C' in pr else (s['g']==pr['g'] and s['d']==pr['d'] and s['s']==0)): s['floor']=pr['kind']
    out=dict(meta=dict(block=snap[0],time=snap[1],built=int(time.time()),totalVerifWeight=int(stats['totalVerifWeight']),emissionPerDay=7200,verifiedShare=0.99,
                       bemUsd=float(sys.argv[1]) if len(sys.argv)>1 else None),fam=FAM,tasks=tasks,boards=boards)
    json.dump(out,open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
    print('written',os.path.getsize(OUT),'bytes; marks',sum(1 for b in boards.values() for s in b['slots'].values() if s.get('floor')),file=sys.stderr)
    from collections import Counter; print('families',Counter(FAM[t['fam']] for t in tasks),file=sys.stderr)
main()
