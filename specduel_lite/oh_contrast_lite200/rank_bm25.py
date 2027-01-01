"""Small dependency-free implementation of rank_bm25's Okapi scoring formula."""
from collections import Counter
import math
class BM25Okapi:
    def __init__(self,corpus,k1=1.5,b=0.75,epsilon=0.25):
        self.k1=k1
        self.n=len(corpus)
        freq=Counter()
        self.rows=[]
        avg=sum(map(len,corpus))/max(1,self.n) or 1.
        for doc in corpus:
            bag=Counter(doc)
            freq.update(bag.keys())
            self.rows.append((bag,k1*(1-b+b*len(doc)/avg)))
        self.idf={w:math.log(self.n-n+.5)-math.log(n+.5) for w,n in freq.items()}
        floor=epsilon*sum(self.idf.values())/max(1,len(freq))
        self.idf={w:v if v>=0 else floor for w,v in self.idf.items()}
    def get_scores(self,query):
        return [sum(self.idf.get(t,0)*cnt*(self.k1+1)/(cnt+den) for t in query if (cnt:=doc.get(t))) for doc,den in self.rows]
