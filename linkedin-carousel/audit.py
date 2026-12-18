"""Analyze one member's official LinkedIn exports locally. Python 3.10+."""
import argparse,csv,html,json,re,statistics
from collections import Counter,defaultdict
from datetime import datetime,date,timedelta
from pathlib import Path

def day(x):
    if isinstance(x,datetime): return x.date()
    if isinstance(x,date): return x
    for fmt in ('%m/%d/%Y','%Y-%m-%d'):
        try: return datetime.strptime(str(x),fmt).date()
        except ValueError: pass
    raise ValueError('Unexpected date format. Use English LinkedIn workbooks.')

def read_book(path):
    import openpyxl
    w=openpyxl.load_workbook(path,data_only=True,read_only=True,keep_links=False)
    def rows(n):return list(w[n].values) if n in w.sheetnames else []
    daily={day(t):(int(i),int(e)) for t,i,e,*_ in rows('ENGAGEMENT')[1:] if t}
    if not daily: raise ValueError('Missing ENGAGEMENT sheet or dates')
    start,end=min(daily),max(daily)
    if len(daily)!=(end-start).days+1:raise ValueError('Missing daily rows')
    ranks={};posts={}
    def add(u,t):
        found=re.search(r'(?:share|ugcPost|activity)[:-](\d{15,22})',str(u))
        key=found[1] if found else str(u).split('?')[0].rstrip('/')
        if posts.setdefault(key,day(t))!=day(t):raise ValueError('Conflicting publication dates')
        return key
    top=rows('TOP POSTS')
    if top and (len(top)<3 or len(top[2])<7 or top[2][2]!='Engagements' or top[2][6]!='Impressions'):
        raise ValueError('Unexpected TOP POSTS layout')
    for u,t,e,_,v,s,i,*_ in top[3:]:
        for url,pub,j,n in [(u,t,1,e),(v,s,0,i)]:
            if url and n not in (None,''):
                ranks.setdefault(add(url,pub),[None,None])[j]=int(n)
    recent=set()
    for u,t,*_ in rows('MOST RECENT POSTS')[1:]:
        if u:recent.add(add(u,t))
    titles={}
    for k in ['AUDIENCE DEMOGRAPHICS','CONTENT DEMOGRAPHICS']:
        titles[k]={str(name):str(share) for field,name,share,*_ in rows(k)[1:] if field=='Job title'}
    w.close()
    return start,end,daily,ranks,posts,recent,titles

def analytics(files):
    books={};names=set()
    for path in files:
        names.add(re.sub(r'_\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d(?: \(\d+\))?$','',path.stem))
        a,b,*rest=read_book(path)
        if (a,b) in books:raise ValueError('Duplicate window. Keep one file per date range.')
        books[a,b]=rest
    if len(names)>1:raise ValueError('Use one account and original filenames per folder.')
    span=min(k[0] for k in books),max(k[1] for k in books)
    full=books.get(span)
    parts=sorted(k for k in books if k!=span) or [span]
    if any(y[0]<=x[1] for x,y in zip(parts,parts[1:])):raise ValueError('Use non-overlapping periods and optionally one overall window.')
    days={};posts={};counts=Counter();periods=[];flags=[]
    for a,b in parts:
        daily,ranks,dates,recent,_=books[a,b]
        days.update(daily)
        for h,dt in dates.items():
            if h in ranks:
                if posts.setdefault(h,dt)!=dt:raise ValueError('Post date mismatch')
                if ranks[h][0]!=None:counts[h]+=ranks[h][0]
                if dt>b:flags.append('Publication after ranking window ending '+str(b))
        periods.append(dict(start=str(a),end=str(b),impressions=sum(z[0] for z in daily.values()),engagements=sum(z[1] for z in daily.values()),ranked=len(ranks)))
    if len(days)!=(span[1]-span[0]).days+1:flags.append('Subperiods have gaps. No estimates for missing dates.')
    ranked=len(posts)
    for daily,ranks,dates,recent,titles in books.values():
        for h,dt in dates.items():
            if posts.setdefault(h,dt)!=dt:raise ValueError('Post dates disagree across sources')
    inside={h:t for h,t in posts.items() if span[0]<=t<=span[1]}
    for row in periods:row['published_min']=sum(row['start']<=str(t)<=row['end'] for t in inside.values())
    totals=full[0] if full else days
    dist=[counts[h] for h in inside if h in counts]
    result=dict(start=str(span[0]),end=str(span[1]),days=len(totals),impressions=sum(z[0] for z in totals.values()),engagements=sum(z[1] for z in totals.values()),distinct_posts=len(posts),ranked_in_subperiods=ranked,published_min=len(inside),publishing_dates_min=len(set(inside.values())),ranked_impressions_sample=len(dist),median_observed_impressions=statistics.median(dist) if dist else None,below_500=sum(n<500 for n in dist),periods=periods,flags=flags)
    result.update(daily_impressions=[totals[t][0] for t in sorted(totals)],peak_date=str(max(sorted(totals),key=lambda t:totals[t][0])))
    if full:
        result.update(overall_links=len(full[2]),titles=full[4],daily_disagreements=[str(t) for t in days if days[t]!=totals[t]],top_three_impressions=sorted([x[0] for x in full[1].values() if x[0]!=None],reverse=True)[:3])
    return result

def csvrows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
def messages(path,owner):
    groups=defaultdict(list); months=Counter()
    for row in csvrows(path):
        if row['IS MESSAGE DRAFT']=='Yes' or not row['CONVERSATION ID']:continue
        dt=datetime.fromisoformat(row['DATE'].removesuffix(' UTC'))
        months[str(dt)[:7]]+=1
        groups[row['CONVERSATION ID']].append((dt,row['FROM']==owner,row['CONTENT'] or '',bool(row['FROM'])))
    threads=[sorted(x,key=lambda z:z[0]) for x in groups.values()]
    sent=[x for x in threads if x[0][1]]
    if not sent:raise ValueError('No sent openers found. Verify --owner against the FROM field.')
    def phrases(x):
        words=re.findall(r'\w+',x[0][2].lower())
        return sorted(set(zip(*(words[i:] for i in range(12)))))
    freq=Counter(g for x in sent for g in phrases(x))
    common=freq.most_common(1)
    repeated=[x for x in sent if common and common[0][1]>1 and common[0][0] in phrases(x)]
    def both(x):return all(sum(v==sender and named and bool(s.strip()) for _,v,s,named in x)>=2 for sender in (True,False))
    return dict(messages=sum(months.values()),threads=len(threads),started=len(sent),shared_12_words=len(repeated),response=sum(any(not mine and named and bool(s.strip()) for _,mine,s,named in x) for x in repeated),two_each=sum(map(both,repeated)),ten_with_two_each=sum(len(x)>=10 and both(x) for x in repeated),peak_months=months.most_common(3))

def render(out,data,color):
    esc=html.escape
    style="""body{margin:6vw auto;padding:0 5vw;max-width:920px;background:#080e1b;color:#f4f7ff;font:18px/1.5 system-ui}h1{font-size:clamp(34px,6vw,72px);line-height:1.02;letter-spacing:-.045em}h2{margin-top:2em}strong,small{color:ACCENT}strong{font-size:clamp(24px,4vw,42px)}section{display:flex;gap:4vw;flex-wrap:wrap}article{display:grid;grid-template-columns:6em auto 3em;align-items:center;gap:1em}i{background:linear-gradient(90deg,#3066fa,ACCENT);height:14px;border-radius:2px}p{color:#c6d4ec}""".replace('ACCENT',color)
    bits=['<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>LinkedIn audit</title><style>'+style+'</style><small>'+esc(data['brand'])+'</small><h1>My LinkedIn history</h1>']
    def stats(items):bits.append('<section>'+''.join(f'<div><strong>{n:,}</strong><br>{label}</div>' for label,n in items)+'</section>')
    if 'analytics' in data:
        a=data['analytics'];bits.append(f"<p>{a['start']} — {a['end']}</p>")
        stats([('impressions',a['impressions']),('engagements',a['engagements']),('post links',a['distinct_posts'])])
        bits.append('<h2>Posts found by publication date</h2><p>Minimum counts from ranked and recent posts. Older posts are excluded from the bars. Partial months can be shorter.</p>')
        peak=max(1,max(r['published_min'] for r in a['periods']))
        for r in a['periods']:
            n=r['published_min'];bits.append(f"""<article title="{r['start']} to {r['end']}"><span>{r['start']}</span><i style="width:{100*n/peak}%"></i><b>{n}</b></article>""")
        if a.get('overall_links') is not None and len(a['periods'])>1:
            bits.append(f"<h2>What the extra exports found</h2><p>{a['overall_links']:,} links in the broad export. {a['distinct_posts']:,} across all windows. At least {a['published_min']:,} published in range, on {a['publishing_dates_min']:,} dates.</p>")
        if a['ranked_impressions_sample']:
            bits.append(f"<p>Median observed impressions across {a['ranked_impressions_sample']:,} ranked posts published during this period <strong>{a['median_observed_impressions']:,.1f}</strong></p><p>Ranking cutoffs can hide impressions. Missing months and different post ages affect comparisons.</p>")
        if a.get('daily_disagreements'):bits.append('<p>Daily figures differ across snapshots on '+', '.join(a['daily_disagreements'])+'. Totals use the broad export.</p>')
        for note in a['flags']:bits.append('<p>'+esc(note)+'</p>')
    if 'inbox' in data:
        m=data['inbox'];bits.append('<h2>Inside my inbox</h2>')
        stats([('messages',m['messages']),('threads',m['threads']),('started by me',m['started'])])
        if m['shared_12_words']:bits.append(f"<p>{m['shared_12_words']:,} opening DMs shared the same 12 consecutive words. {m['response']:,} threads had a message back, including short acknowledgements.</p>")
    bits.append('<p>Source · My LinkedIn exports</p></html>')
    (out/'report.html').write_text(''.join(bits),encoding='utf8')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path);parser.add_argument('--out',type=Path,default=Path('results'))
    parser.add_argument('--brand',default='Personal audit');parser.add_argument('--accent',default='#49e1fb')
    parser.add_argument('--owner',help='Opt into message analysis with the exact profile name from FROM')
    parser.add_argument('--headline',help='Short custom cover title')
    args=parser.parse_args()
    if not re.fullmatch('#[0-9a-fA-F]{6}',args.accent):parser.error('Expected #RRGGBB')
    data={'brand':args.brand}
    files=sorted(args.folder.glob('AggregateAnalytics_*.xlsx'))
    if files:data['analytics']=analytics(files)
    if args.owner:data['inbox']=messages(args.folder/'messages.csv',args.owner)
    if len(data)==1:parser.error('Supply official AggregateAnalytics_*.xlsx files or opt into messages with --owner')
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/'audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    render(args.out,data,args.accent)

    from slides import make
    make(args.out,data,args.accent,args.headline)
