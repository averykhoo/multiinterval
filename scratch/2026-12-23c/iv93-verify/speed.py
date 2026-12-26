from lib2 import *
r=random.Random(3)
def t(lab,fs):
    best=9
    for _ in range(5):
        s=time.perf_counter()
        for f in fs:f()
        best=min(best,time.perf_counter()-s)
    print(which,lab,f'{best/len(fs)*1e6:.1f} us')
xs=[M(a:=r.uniform(-7,7),a+r.uniform(0,6),start_closed=False) for _ in range(4000)]
tie=[M(0.0,2*math.pi,start_closed=False)]*4000
t('cos',[x.cos for x in xs]);t('sin',[x.sin for x in xs]);t('cos tie',[x.cos for x in tie])
def rv(lo,hi,w,n):
    o=[]
    for _ in range(n):
        u,v=sorted((r.uniform(-1,1),r.uniform(-1,1)));a=r.uniform(lo,hi);o.append((M(u,v,start_closed=False,end_closed=False),M(a,a+w*max(1,math.ulp(a)))))
    return [lambda c=c,x=x:mi.sin_rev(c,x) for c,x in o]
t('near sin_rev enumerated',rv(-50,50,20,300));t('near sin_rev hull',rv(-50,50,8000,200));t('far sin_rev 1e15',rv(1e15,9e15,1e6,200));t('far 1e300',rv(1e299,1e300,1e6,40))
