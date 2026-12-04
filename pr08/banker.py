"""Алгоритм банкира: проверка безопасного состояния."""
ALLOCATION=[[0,1,0],[2,0,0],[3,0,2],[2,1,1],[0,0,2]]
MAX=[[7,5,3],[3,2,2],[9,0,2],[2,2,2],[4,3,3]]
AVAILABLE=[3,3,2]
def safe_sequence(allocation, maximum, available):
    need=[[m-a for m,a in zip(mrow,arow)] for mrow,arow in zip(maximum,allocation)]
    work=available[:]; finished=[False]*len(allocation); sequence=[]
    while len(sequence)<len(allocation):
        found=False
        for i in range(len(allocation)):
            if not finished[i] and all(n<=w for n,w in zip(need[i],work)):
                work=[w+a for w,a in zip(work,allocation[i])]
                finished[i]=True; sequence.append(f"P{i}"); found=True
        if not found: return None
    return sequence
if __name__ == "__main__":
    seq=safe_sequence(ALLOCATION,MAX,AVAILABLE)
    print("безопасная последовательность:", " -> ".join(seq) if seq else "отсутствует")

