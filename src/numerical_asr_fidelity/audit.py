"""Independent plan reader, using integer terms and separately encoded pronunciations."""
from collections import Counter
from fractions import Fraction
from functools import cache
from itertools import combinations
from .design import Family, layout, pools, require

SMALL = dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split(),range(1,18)))
DECADES = dict(zip("twenty thirty forty fifty sixty seventy eighty".split(),range(20,90,10)))
LOOKUP = SMALL | {t+" "+u:d+n for t,d in DECADES.items() for u,n in SMALL.items() if n<10}


def check_plan(f: Family, plan: dict, answers: dict) -> None:
    require(set(plan)=={"MA","MB","LA","LB","N"} and plan["N"]==(), "plan shape")
    require(set(answers)=={"A","B","W"} and answers["W"]==f.w, "response keys")
    require(f.u != f.v and min(f.u,f.v)>=1 and max(f.u,f.v)<=17, "operands")
    for label, operands in (("A",(f.u,f.v)),("B",(f.v,f.u))):
        row = plan["M"+label]
        require(len(row)==5 and row[1::2]==("plus","minus"),"operators")
        x, p, q = (LOOKUP.get(t,-1) for t in row[::2])
        require((x,p,q)==(f.x,*operands) and x>0,"order")
        require(plan["L"+label]==(row[0],"then",row[2],"then",row[4]),"list order")
        require(sum([x,p,-q])==answers[label],"incorrect reference")
    a,b,w = (answers[k] for k in "ABW")
    require(a+b==2*f.x and a-b==2*(f.u-f.v),"arithmetic")
    require(min(a,b)<w<max(a,b) and min(abs(w-a),abs(w-b))>=2, "distance")
    require(all(20<n<90 and n%10 for n in (a,b,w)),"cardinals")
    require(not {a,b,w} & {f.x,f.u,f.v,f.x+f.u,f.x+f.v},"operand collision")


@cache
def independent_distance(a: int,b: int) -> Fraction:
    # One character per phoneme, including single codes for diphthongs.
    def code(n: int) -> str:
        return ["twEntI","HZtI","fOrtI","fiftI","sikstI","sEvAntI","YtI"][n//10-2] + [
            "wAn","tU","HrI","fOr","fVv","siks","sEvAn","Yt","nVn"][n%10-1]
    # ER is a single vowel, distinct from EH and R.
    a1,b1 = code(a),code(b)
    mat = {}
    for i in range(len(a1)+1):
        for j in range(len(b1)+1):
            mat[i,j] = max(i,j) if not i*j else min(mat[i-1,j]+1,mat[i,j-1]+1,
                                                     mat[i-1,j-1]+(a1[i-1]!=b1[j-1]))
    return Fraction(mat[i,j],max(i,j))


def audit_pools() -> dict:
    summary, counts = {}, Counter()
    assigned = layout()
    require(len(assigned)==32 and len(set(assigned.values()))==32,"balance")
    for x,(chosen,phase) in sorted(assigned.items()):
        actual, excluded = pools(x)
        counts.update(excluded)
        # Enumerate the low and high answers first, independently of operand loops.
        candidates = {k[:2]:[] for k in actual}
        total = 0
        for low in range(21,x):
            high = 2*x-low
            if high>89 or not low%10 or not high%10:
                continue
            for w in range(low+2,high-1):
                if w==x or not w%10:
                    continue
                l,r = independent_distance(w,low),independent_distance(w,high)
                if l==r:
                    continue
                for u,v in combinations(range(1,18),2):
                    if v-u != x-low or {low,high,w} & {x+u,x+v}:
                        continue
                    for side,p,q,da,db in (("B",u,v,l,r),("A",v,u,r,l)):
                        candidates[side,"A" if da<db else "B"].append(
                            (min(da,db),abs(da-db),Family(x,p,q,w)))
        sizes = {}
        for key,rows in candidates.items():
            levels = sorted(set(r[0] for r in rows))
            m = len(levels)//3
            require(m>=1,"empty stratum")
            for tail,levels_kept in (("near",levels[:m]),("far",levels[-m:])):
                group = key+(tail,)
                expected = tuple(f for d,_,f in sorted(rows) if d in levels_kept)
                require(actual[group]==expected and bool(expected),"independent pool mismatch")
                for f in expected:
                    check_plan(f,f.plan(),f.answers)
                sizes["-".join(group)] = len(expected)
                total += len(expected)
        require(total+sum(excluded.values())==sum(2*abs(u-v)-1 for u in range(1,18)
                                                    for v in range(1,18) if u!=v),"loss accounting")
        summary[x] = dict(phase=phase,assigned="-".join(chosen),sizes=sizes)
    return {"strata":summary,"exclusions":dict(counts)}
