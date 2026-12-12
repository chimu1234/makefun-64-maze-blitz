"""Benchmark solver variants on kit practice + synthetic mazes. Not shipped logic copy."""
import random, time
from collections import deque

KIT='kit/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit'

def parse(data):
    toks=data.split(); t=int(toks[0]); i=1; mazes=[]
    for _ in range(t):
        r=int(toks[i]); c=int(toks[i+1]); i+=2
        mazes.append((r,c,toks[i:i+r])); i+=r
    return mazes

# V1 plain deque BFS (r,c) tuples
def v1(r,c,rows):
    s=e=None
    for y,row in enumerate(rows):
        x=row.find(b'S')
        if x>=0: s=(y,x)
        x=row.find(b'E')
        if x>=0: e=(y,x)
    seen={s}; q=deque([(s[0],s[1],0)])
    while q:
        y,x,d=q.popleft()
        if (y,x)==e: return d
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny,nx=y+dy,x+dx
            if 0<=ny<r and 0<=nx<c and rows[ny][nx]!=35 and (ny,nx) not in seen:
                seen.add((ny,nx)); q.append((ny,nx,d+1))
    return -1

def padded(r,c,rows):
    g=bytearray(b'#'.join(rows)); w=c+1
    return g,w,g.find(83),g.find(69)

# V2 flat bytearray BFS, list queue, layer count
def v2(r,c,rows):
    g,w,s,e=padded(r,c,rows)
    g[s]=35; q=[s]; head=0; d=0
    while head<len(q):
        for _ in range(len(q)-head):
            u=q[head]; head+=1
            for v in (u+1,u-1,u+w,u-w):
                if v==e: return d+1
                if 0<=v<len(g) and g[v]!=35:
                    g[v]=35; q.append(v)
        d+=1
    return -1

# V3 bidirectional flat, smaller frontier, side marks 1/2 (walls 35)
def v3(r,c,rows):
    g,w,s,e=padded(r,c,rows)
    # pad top/bottom to avoid bounds checks: prepend/append wall row
    g=bytearray(b'#'*w)+g+bytearray(b'#'*w); s+=w; e+=w
    g[s]=1; g[e]=2; fa=[s]; fb=[e]; da=db=0
    while fa and fb:
        if len(fa)<=len(fb):
            nf=[]; ap=nf.append
            for u in fa:
                for v in (u+1,u-1,u+w,u-w):
                    m=g[v]
                    if m==2: return da+1+db
                    if m!=35 and m!=1:
                        g[v]=1; ap(v)
            fa=nf; da+=1
        else:
            nf=[]; ap=nf.append
            for u in fb:
                for v in (u+1,u-1,u+w,u-w):
                    m=g[v]
                    if m==1: return db+1+da
                    if m!=35 and m!=2:
                        g[v]=2; ap(v)
            fb=nf; db+=1
    return -1

TRANS=bytes.maketrans(b'.#SE',b'1011')
# V4 bit-parallel unidirectional packed bits
def v4(r,c,rows):
    grid=b'#'.join(rows); w=c+1; L=len(grid)
    openm=int(grid.translate(TRANS),2)
    s=grid.find(83); e=grid.find(69)
    f=1<<(L-1-s); goal=1<<(L-1-e)
    un=openm ^ f; d=0
    while f:
        raw=(f<<1)|(f>>1)|(f<<w)|(f>>w)
        if raw & goal: return d+1
        f=raw & un; un ^= f; d+=1
    return -1

# V5 bit-parallel bidirectional, smaller frontier by bit_count
def v5(r,c,rows):
    grid=b'#'.join(rows); w=c+1; L=len(grid)
    openm=int(grid.translate(TRANS),2)
    s=grid.find(83); e=grid.find(69)
    fa=1<<(L-1-s); fb=1<<(L-1-e)
    un=openm ^ fa ^ fb; da=db=0
    while fa and fb:
        if fa.bit_count()<=fb.bit_count():
            raw=(fa<<1)|(fa>>1)|(fa<<w)|(fa>>w)
            if raw & fb: return da+1+db
            fa=raw & un; un ^= fa; da+=1
        else:
            raw=(fb<<1)|(fb>>1)|(fb<<w)|(fb>>w)
            if raw & fa: return db+1+da
            fb=raw & un; un ^= fb; db+=1
    return -1

# V6 bit bidirectional balanced (alternate)
def v6(r,c,rows):
    grid=b'#'.join(rows); w=c+1; L=len(grid)
    openm=int(grid.translate(TRANS),2)
    s=grid.find(83); e=grid.find(69)
    fa=1<<(L-1-s); fb=1<<(L-1-e)
    un=openm ^ fa ^ fb; da=db=0
    while fa and fb:
        raw=(fa<<1)|(fa>>1)|(fa<<w)|(fa>>w)
        if raw & fb: return da+1+db
        fa=raw & un; un ^= fa; da+=1
        if not fa: break
        raw=(fb<<1)|(fb>>1)|(fb<<w)|(fb>>w)
        if raw & fa: return db+1+da
        fb=raw & un; un ^= fb; db+=1
    return -1

VARIANTS=[('v1 deque tuples',v1),('v2 flat BFS',v2),('v3 bidir flat',v3),
          ('v4 bit uni',v4),('v5 bit bidir small',v5),('v6 bit bidir bal',v6)]

def gen(kind,r,c,rng):
    g=[bytearray(b'.'*c) for _ in range(r)]
    if kind=='open': pass
    elif kind=='random30':
        for y in range(r):
            for x in range(c):
                if rng.random()<0.30: g[y][x]=35
    elif kind=='dense45':
        for y in range(r):
            for x in range(c):
                if rng.random()<0.45: g[y][x]=35
    elif kind=='serpentine':
        for y in range(r):
            if y%2==1:
                for x in range(c): g[y][x]=35
                g[y][c-1 if (y//2)%2==0 else 0]=46
    elif kind=='perfect':
        # walls everywhere, carve cells on odd coords + passages (simple DFS)
        g=[bytearray(b'#'*c) for _ in range(r)]
        stack=[(1,1)]; g[1][1]=46
        while stack:
            y,x=stack[-1]; opts=[]
            for dy,dx in ((2,0),(-2,0),(0,2),(0,-2)):
                ny,nx=y+dy,x+dx
                if 0<ny<r-1 and 0<nx<c-1 and g[ny][nx]==35: opts.append((ny,nx))
            if not opts: stack.pop(); continue
            ny,nx=rng.choice(opts); g[(y+ny)//2][(x+nx)//2]=46; g[ny][nx]=46; stack.append((ny,nx))
    elif kind=='pocket':
        # E boxed in corner pocket, rest open
        for i in range(3):
            g[i][2]=35; g[2][i]=35
    elif kind=='rooms':
        for y in range(r):
            for x in range(c):
                if y%10==9 and x%7!=3: g[y][x]=35
                if x%12==11 and y%6!=2: g[y][x]=35
    # place S E
    if kind=='pocket':
        g[r-1][0]=83; g[0][0]=69
    elif kind=='perfect':
        g[1][1]=83; g[r-2 if r%2 else r-3][c-2 if c%2 else c-3]=69
    else:
        g[0][0]=83; g[r-1][c-1]=69
    return (r,c,[bytes(row) for row in g])

def bench(name,mazes,reps=3):
    print(f"\n== {name}: {len(mazes)} mazes, {sum(r*c for r,c,_ in mazes)} cells")
    ref=None
    for vn,fn in VARIANTS:
        out=[fn(r,c,rows) for r,c,rows in mazes]
        if ref is None: ref=out
        ok = out==ref
        best=9e9
        for _ in range(reps):
            s=time.perf_counter()
            for r,c,rows in mazes: fn(r,c,rows)
            best=min(best,time.perf_counter()-s)
        print(f"{vn:20s} {best*1000:9.2f} ms  ok={ok} ans_sum={sum(out)}")

if __name__=='__main__':
    practice=parse(open(f'{KIT}/examples/input/p1-practice.in','rb').read())
    edges=parse(open(f'{KIT}/examples/input/ex2-edges.in','rb').read())
    bench('practice',practice)
    bench('edges',edges,reps=20)
    rng=random.Random(42)
    for kind,r,c,n in [('open',120,120,17),('open',100,100,25),('random30',60,60,64),
                       ('dense45',80,80,39),('serpentine',117,117,18),('perfect',119,119,17),
                       ('pocket',120,120,17),('rooms',100,100,25)]:
        mazes=[gen(kind,r,c,rng) for _ in range(n)]
        bench(f'{kind} {r}x{c} x{n}',mazes)

# --- revision candidates ---
def v3b(r,c,rows):
    """flat bidir, unrolled neighbours, local binding"""
    w=c+1
    g=bytearray(b'#'*w); g+=b'#'.join(rows); g+=b'#'*w
    s=g.find(83); e=g.find(69); g[s]=1; g[e]=2
    fa=[s]; fb=[e]; da=db=0
    while fa and fb:
        if len(fa)<=len(fb):
            nf=[]; ap=nf.append
            for u in fa:
                v=u+1; m=g[v]
                if m==2: return da+1+db
                if m!=35 and m!=1: g[v]=1; ap(v)
                v=u-1; m=g[v]
                if m==2: return da+1+db
                if m!=35 and m!=1: g[v]=1; ap(v)
                v=u+w; m=g[v]
                if m==2: return da+1+db
                if m!=35 and m!=1: g[v]=1; ap(v)
                v=u-w; m=g[v]
                if m==2: return da+1+db
                if m!=35 and m!=1: g[v]=1; ap(v)
            fa=nf; da+=1
        else:
            nf=[]; ap=nf.append
            for u in fb:
                v=u+1; m=g[v]
                if m==1: return db+1+da
                if m!=35 and m!=2: g[v]=2; ap(v)
                v=u-1; m=g[v]
                if m==1: return db+1+da
                if m!=35 and m!=2: g[v]=2; ap(v)
                v=u+w; m=g[v]
                if m==1: return db+1+da
                if m!=35 and m!=2: g[v]=2; ap(v)
                v=u-w; m=g[v]
                if m==1: return db+1+da
                if m!=35 and m!=2: g[v]=2; ap(v)
            fb=nf; db+=1
    return -1

def v7(r,c,rows):
    """bit bidir balanced, 2 layers unrolled per side per loop"""
    grid=b'#'.join(rows); w=c+1; L=len(grid)
    openm=int(grid.translate(TRANS),2)
    s=grid.find(83); e=grid.find(69)
    fa=1<<(L-1-s); fb=1<<(L-1-e)
    un=openm ^ fa ^ fb; da=db=0
    while fa and fb:
        raw=(fa<<1)|(fa>>1)|(fa<<w)|(fa>>w)
        if raw & fb: return da+1+db
        fa=raw & un; un ^= fa; da+=1
        if not fa: break
        raw=(fa<<1)|(fa>>1)|(fa<<w)|(fa>>w)
        if raw & fb: return da+1+db
        fa=raw & un; un ^= fa; da+=1
        if not fa: break
        raw=(fb<<1)|(fb>>1)|(fb<<w)|(fb>>w)
        if raw & fa: return db+1+da
        fb=raw & un; un ^= fb; db+=1
        if not fb: break
        raw=(fb<<1)|(fb>>1)|(fb<<w)|(fb>>w)
        if raw & fa: return db+1+da
        fb=raw & un; un ^= fb; db+=1
    return -1

def hybrid(r,c,rows):
    # open density via C count on joined grid would double-join; count rows cheap? use sum count
    # estimate: walls count
    walls=0
    for row in rows: walls+=row.count(35)
    if walls*20 <= r*c*9:  # open >=55%? walls<=45%
        return v7(r,c,rows)
    return v3b(r,c,rows)

def hybrid2(r,c,rows):
    walls=0
    for row in rows: walls+=row.count(35)
    if walls*5 <= r*c*2:  # walls<=40% open>=60%
        return v7(r,c,rows)
    return v3b(r,c,rows)

def flat_grid(r,c,grid,s,e):
    w=c+1
    g=bytearray(b'#'*w); g+=grid; g+=b'#'*w; s+=w; e+=w
    g[s]=1; g[e]=2; fa=[s]; fb=[e]; da=db=0
    while fa and fb:
        if len(fa)<=len(fb):
            nf=[]; ap=nf.append
            for u in fa:
                v=u+1; m=g[v]
                if m==2: return da+1+db
                if m>35: g[v]=1; ap(v)
                v=u-1; m=g[v]
                if m==2: return da+1+db
                if m>35: g[v]=1; ap(v)
                v=u+w; m=g[v]
                if m==2: return da+1+db
                if m>35: g[v]=1; ap(v)
                v=u-w; m=g[v]
                if m==2: return da+1+db
                if m>35: g[v]=1; ap(v)
            fa=nf; da+=1
        else:
            nf=[]; ap=nf.append
            for u in fb:
                v=u+1; m=g[v]
                if m==1: return db+1+da
                if m>35: g[v]=2; ap(v)
                v=u-1; m=g[v]
                if m==1: return db+1+da
                if m>35: g[v]=2; ap(v)
                v=u+w; m=g[v]
                if m==1: return db+1+da
                if m>35: g[v]=2; ap(v)
                v=u-w; m=g[v]
                if m==1: return db+1+da
                if m>35: g[v]=2; ap(v)
            fb=nf; db+=1
    return -1

def bit_grid(r,c,grid,s,e,openm):
    w=c+1; L=len(grid)
    fa=1<<(L-1-s); fb=1<<(L-1-e)
    un=openm ^ fa ^ fb; da=db=0
    while fa and fb:
        raw=(fa<<1)|(fa>>1)|(fa<<w)|(fa>>w)
        if raw & fb: return da+1+db
        fa=raw & un; un ^= fa; da+=1
        if not fa: break
        raw=(fb<<1)|(fb>>1)|(fb<<w)|(fb>>w)
        if raw & fa: return db+1+da
        fb=raw & un; un ^= fb; db+=1
    return -1

def hybrid3(r,c,rows,deg_thresh=2.25,d0_thresh=10):
    grid=b'#'.join(rows); w=c+1
    s=grid.find(83); e=grid.find(69)
    sr,sc=divmod(s,w); er,ec=divmod(e,w)
    if abs(sr-er)+abs(sc-ec)<=d0_thresh:
        return flat_grid(r,c,grid,s,e)
    openm=int(grid.translate(TRANS),2)
    oc=openm.bit_count()
    deg=2*((openm&(openm<<1)).bit_count()+(openm&(openm<<w)).bit_count())/oc
    if deg<deg_thresh:
        return flat_grid(r,c,grid,s,e)
    return bit_grid(r,c,grid,s,e,openm)
