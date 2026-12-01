#!/usr/bin/env python3
"""Writes tasks.json: the 267 Proof-of-Design tasks with English names and a family for the map.

The task bank is frozen on chain, so this only needs to run again if a name or a family rule changes.
Source: https://tapeout.net/pod/pod-templates.json (names are Chinese there; RULES translate them).

Usage: python3 tools/make_tasks.py"""
import json,os,re,sys,urllib.request
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tasks.json')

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


def main():
    req=urllib.request.Request('https://tapeout.net/pod/pod-templates.json',headers={'user-agent':'Mozilla/5.0','origin':'https://tapeout.net'})
    rows=json.load(urllib.request.urlopen(req,timeout=40))['rows']; tasks=[]; bad=[]
    for t in sorted(rows,key=lambda r:r['taskId']):
        e=en(t['name'])
        if not e or re.search(r'[\u4e00-\u9fff]',e): bad.append((t['taskId'],t['name'])); e=e or t['name']
        tasks.append(dict(id=t['taskId'],zh=t['name'],en=e,fam=family(e,t['kind']),kind=t['kind'],nIn=t['nIn'],nOut=t['nOut'],cyc=t['cycles'],refG=t['gates'],refC=int(t['cost'])))
    if bad: sys.exit('untranslated task names: %r'%bad)
    json.dump(dict(fam=FAM,tasks=tasks),open(OUT,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('tasks.json:',len(tasks),'tasks')

if __name__=='__main__': main()
