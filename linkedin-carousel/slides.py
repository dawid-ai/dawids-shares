"""Local 4:5 carousel renderer. Only uses the aggregate report."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageColor
from pathlib import Path
import math,random,statistics,zipfile,io
from datetime import date

def make(out, data, accent, headline=None):
    night='#070d1a'; white='#f6f9ff'; grey='#b4c5df'
    alt='#ff7947' if ImageColor.getrgb(accent)[2]>135 else '#48eaff'
    def number(x):return f"{int(x):,}" if int(x)==x else f"{x:,}"
    pages=[];scale=2
    def xy(x,y):return round(x*scale),round(y*scale)
    def line(x,y,X,Y,c,w):draw.line([xy(x,y),xy(X,Y)],fill=c,width=max(1,round(w*scale)))
    def dot(x,y,r,c):draw.ellipse([xy(x-r,y-r),xy(x+r,y+r)],fill=c)
    def font(size):
        for path in ['seguibl.ttf','Arial Bold.ttf','DejaVuSans-Bold.ttf','/System/Library/Fonts/Supplemental/Arial Bold.ttf']:
            try:return ImageFont.truetype(path,size*scale)
            except OSError:pass
        return ImageFont.load_default(size=size*scale)
    def text(x,y,s,n=36,c=white,width=948,anchor='l'):
        s=str(s)
        f=font(n)
        while f.getlength(s)>width*scale and n>9:
            n-=1;f=font(n)
        draw.text(xy(x,y),s,font=f,fill=c,anchor=anchor+'s')
    def start(tag,title,sub):
        nonlocal canvas,draw
        canvas=Image.new('RGB',xy(1080,1350),night);draw=ImageDraw.Draw(canvas)
        rng=random.Random(17)
        for i in range(1200):dot(rng.randrange(1080),rng.randrange(235,1010),rng.random(),rng.choice(['#24445b','#23304d','#3b3440']))
        text(58,70,data['brand'],28,white,610)
        text(1022,70,tag,24,accent,320,'r')
        text(53,186,title,85)
        text(58,248,sub,32,grey)
    def glow():
        nonlocal draw,lights
        lights=Image.new('RGB',canvas.size)
        draw=ImageDraw.Draw(lights)
    def light():
        nonlocal draw,canvas
        blur=lights.resize((540,675))
        for r in (4,20):
            canvas=ImageChops.add(canvas,blur.filter(ImageFilter.GaussianBlur(r)).resize(canvas.size))
        canvas=ImageChops.add(canvas,lights);draw=ImageDraw.Draw(canvas)
    def finish(head,one,two,foot):
        line(60,1030,1020,1030,'#30465f',2)
        text(58,1123,head,58)
        text(60,1187,one,34,grey);text(60,1235,two,34,grey)
        text(60,1310,foot,23,accent,845)
        text(1020,1310,str(len(pages)+1).zfill(2),24,grey,70,'r')
        pages.append(canvas)
    canvas=draw=lights=None
    a=data.get('analytics')
    if a:
        vals=a['daily_impressions']
        foot=a['start']+'   /   '+a['end']
        start('LINKEDIN',headline or 'My LinkedIn in orbit',f"{len(vals):,} days of impressions, starting at the top and moving clockwise.")
        glow()
        peak=max(1,max(vals))
        for j,v in enumerate(vals):
            t=2*math.pi*j/len(vals);sn=math.sin(t);cs=-math.cos(t)
            r=191+158*math.log1p(v)/math.log1p(peak)
            col=alt if v and v>=peak*.5 else accent
            line(540+sn*188,634+cs*188,540+sn*r,634+cs*r,col,min(8,760/len(vals)))
            dot(540+sn*r,634+cs*r,2.4,col)
        light()
        text(540,650,f"{a['impressions']:,}",79,white,337,'m')
        text(540,704,'IMPRESSIONS',25,grey,300,'m')
        finish(f"{a['engagements']:,} engagements", 'Longer rays mean more impressions on a logarithmic scale.', 'The second color marks days at or above half my peak.',foot)
        start('IMPRESSIONS','My busiest day', 'Daily impressions on all my posts, including older ones.')
        text(51,452,f'{max(vals):,}',162,accent)
        text(61,527,'on '+a['peak_date'],40)
        glow()
        for j,v in enumerate(vals):
            x=64+(j+.5)*948/len(vals)
            line(x,937,x,937-max(1,v*348/peak),alt if v==peak else accent,min(32,750/len(vals)))
        light()
        text(61,993,a['start'],24,grey);text(1018,993,a['end'],24,grey,350,'r')
        finish(f'{number(statistics.median(vals))} on the median day','The median includes quiet days, even if I published nothing.', 'Each bar is a day in the export.',foot)
        top=a.get('top_three_impressions',[])
        if len(top)==3 and a['impressions'] and 0<=sum(top)<=a['impressions']:
            pct=sum(top)/a['impressions']
            start('OUTLIERS','My top three posts','Their share of all impressions in this reporting period.')
            text(48,510,f'{pct:.1%}',184,accent)
            glow()
            for i in range(200):dot(84+i%20*48,590+i//20*40,10,accent if i<round(pct*200) else '#24435d')
            light()
            finish(f'{sum(top):,} impressions together','Individual totals, ranked from highest to lowest','     /     '.join(f'{x:,}' for x in top),foot)
        if a['ranked_impressions_sample']:
            n=a['ranked_impressions_sample'];k=a['below_500']
            start('DISTRIBUTION','My typical post',f'{n:,} posts published in range with ranked impression data.')
            text(50,510,f"{number(a['median_observed_impressions'])}",190,accent)
            text(58,580,'median observed impressions',42)
            glow()
            for j in range(100):
                x=69+j*9.5
                line(x,700,x,865,alt if j<round(k/n*100) else '#285674',6)
            light()
            text(60,950,f'{k:,} below 500',36,alt,450);text(1020,950,f'{n-k:,} at 500 or more',36,white,480,'r')
            finish('A ranking can miss quiet posts.','Totals include only periods where a post appeared in the','rankings. Newer posts also had less time to collect views.',foot)
    m=data.get('inbox')
    if m:
        start('INBOX','Inside my DMs','Each bar represents one of my busiest months by message count.')
        for j,(month,n) in enumerate(m['peak_months']):
            y=411+j*210
            text(60,y,month,43);text(1020,y,f'{n:,}',62,accent,450,'r')
            line(63,y+62,63+950*n/m['peak_months'][0][1],y+62,accent,25)
        finish(f"{m['messages']:,} messages",f"Across {m['threads']:,} threads, my name was on the first message",f"in {m['started']:,} of them.",'ALL EXPORTED MESSAGES   /   DRAFTS EXCLUDED')
    with zipfile.ZipFile(out/'slides.zip','w') as z:
        for j,page in enumerate(pages,1):
            buf=io.BytesIO();page.save(buf,'PNG');z.writestr(f'{j:02}.png',buf.getvalue())
    pages[0].save(out/'carousel.pdf',save_all=True,append_images=pages[1:],resolution=180,quality=94,title='My LinkedIn in orbit')
