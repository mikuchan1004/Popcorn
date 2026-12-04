"""Read-only in-memory indexes of the six separate KMRD CSVs. No ML or DB writes."""
import csv
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import unicodedata

DATA = Path(__file__).resolve().parent / 'data'
def norm(s):
    if not s:return ''
    return ''.join(c for c in unicodedata.normalize('NFKC',str(s)).casefold() if c.isalnum())

def rows(name):
    with (DATA / (name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

class Catalog:
    def __init__(self):
        self.movies={r['movie']:r for r in rows('movies')}
        self.people={r['people']:r for r in rows('peoples')}
        self.genres=defaultdict(list);self.countries=defaultdict(list);self.by_genre=defaultdict(set)
        self.cast=defaultdict(list);self.by_person=defaultdict(list);self.ratings={}
        for r in rows('genres'):
            if r['movie'] in self.movies:
                self.genres[r['movie']].append(r['genre']);self.by_genre[r['genre']].add(r['movie'])
        for r in rows('countries'):
            if r['movie'] in self.movies:self.countries[r['movie']].append(r['country'])
        for r in rows('castings'):
            m,p=r['movie'],r['people']
            if m in self.movies and p in self.people:
                self.cast[m].append(p);self.by_person[p].append(m)
        stats=defaultdict(lambda:[0,0])
        for r in rows('rates'):
            if r['movie'] in self.movies:
                try: v=int(r['rate'])
                except ValueError: continue
                if 0<=v<=10:
                    s=stats[r['movie']];s[0]+=v;s[1]+=1
        self.ratings={m:(round(s/n,2),n) for m,(s,n) in stats.items()}
        self.movie_keys={m:(norm(r['title']),norm(r['title_eng'])) for m,r in self.movies.items()}
        self.person_keys={p:(norm(r['korean']),norm(r['original'])) for p,r in self.people.items()}
        self.popular=sorted(self.movies,key=lambda m:(-self.ratings.get(m,(0,0))[1],int(m)))
        self.genre_order=sorted(self.by_genre,key=lambda g:(-len(self.by_genre[g]),g))
    def summary(self,m):
        r=self.movies[m];avg,count=self.ratings.get(m,(None,0))
        return dict(kmrd_movie_id=m,title=r['title'] or r['title_eng'] or '제목 미확인',original_title=r['title_eng'],year=r['year'] if r['year']!='-1' else '',grade=r['grade'],genres=list(dict.fromkeys(self.genres.get(m,[]))),countries=list(dict.fromkeys(self.countries.get(m,[]))),rating_average=avg,rating_count=count,roles=[])
    def person(self,p):
        r=self.people[p];return dict(kmrd_person_id=p,name=r['korean'] or r['original'] or '이름 미확인',original_name=r['original'])
    def movie(self,m):
        if m not in self.movies:return None
        return dict(self.summary(m),people=[dict(self.person(p),roles=[]) for p in dict.fromkeys(self.cast.get(m,[]))])
    def person_movies(self,p,kind):
        if kind!='kmrd' or p not in self.people:return None
        return dict(person=self.person(p),movies=[self.summary(m) for m in dict.fromkeys(self.by_person.get(p,[]))])
    def search(self,q,kind,genres,page,size):
        key=norm(q)
        if kind=='people':
            ids=[p for p,ns in self.person_keys.items() if not key or any(key in n for n in ns)]
            if key:ids.sort(key=lambda p:(key not in self.person_keys[p],-len(self.by_person.get(p,[])),int(p)))
            items=[]
            for p in ids[(page-1)*size:page*size]:
                ms=list(dict.fromkeys(self.by_person.get(p,[])));items.append(dict(self.person(p),movie_count=len(ms),movies=[self.summary(m) for m in ms[:3]]))
        else:
            allowed=None
            for g in genres:
                group=self.by_genre.get(g,set());allowed=group.copy() if allowed is None else allowed & group
            ids=[m for m in self.popular if (allowed is None or m in allowed) and (not key or any(key in n for n in self.movie_keys[m]))]
            if key:ids.sort(key=lambda m:key not in self.movie_keys[m])
            items=[self.summary(m) for m in ids[(page-1)*size:page*size]]
        return dict(source='KMRD',items=items,total=len(ids),page=page,page_size=size)
    def home(self):
        top=[self.summary(m) for m in self.popular[:10]]
        return dict(source='KMRD',movie_count=len(self.movies),person_count=len(self.people),genres=self.genre_order,top=top,sections=[dict(genre=g,movies=self.search('','movies',[g],1,6)['items']) for g in ('SF','드라마','액션') if g in self.by_genre])

@lru_cache(maxsize=1)
def get_catalog():return Catalog()
def movie(m):return get_catalog().movie(m)
def person_movies(p,kind):return get_catalog().person_movies(p,kind)
