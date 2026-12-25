"""Local feed fixes for Job Alert."""
import job_alert as j
import html,re,urllib.request,urllib.error,json

def install(india):
    # One sequential Workday worker. Keep a shared pacing clock but isolate 429s.
    j.WORKDAY_GAP=8
    original=j.http
    limited=set()
    def reset():
        limited.clear()
        globals()["used_backup"]=False
    def request(url,*args,**kw):
        if url.startswith('https://api.smartrecruiters.com/') and '/postings?limit=' in url:
            if india:
                url=url.replace('/postings?limit=','/postings?country=in&limit=')
            result=original(url,*args,**kw)
            for job in result.get('content') or []:
                location=job.get('location') or {}
                if str(location.get('country')).lower()=='in':location['country']='India'
            return result
        if kw.get('workday'):
            host=urllib.parse.urlsplit(url).hostname
            j._state['workday_blocked']=host in limited
            try:
                result=original(url,*args,**kw)
                if url.endswith('/jobs') and not isinstance(result.get('jobPostings'),list):
                    raise j.FetchError('Missing Workday job postings')
                return result
            finally:
                if j._state['workday_blocked']:limited.add(host)
                j._state['workday_blocked']=False
        if india and url.startswith('https://jpmc.fa.oraclecloud.com/hcmRestApi/'):
            url=url.replace('sortBy=', 'locationId=300000000289360,locationLevel=country,sortBy=')
            try:
                with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':j.UA,'Accept':'application/json'}),timeout=j.TIMEOUT) as r:
                    data=json.load(r)
                if not data.get('items') or not data['items'][0].get('requisitionList'):
                    raise j.FetchError('No JPMorgan postings returned')
                return data
            except urllib.error.HTTPError as exc:
                outage=b'Unplanned Outage' in exc.read(4096)
                raise j.FetchError('Oracle outage' if outage else 'HTTP '+str(exc.code)) from exc
        return original(url,*args,**kw)
    j.http=request
    oracle=j.FETCHERS['oracle']
    def fetch(src,ctx):
        if not india or src['host']!='jpmc.fa.oraclecloud.com':return oracle(src,ctx)
        try:
            result=oracle(src,ctx)
            if not result:raise j.FetchError('Empty JPMorgan results')
            return result
        except (j.FetchError,OSError,ValueError,KeyError,TypeError) as exc:
            j.log('JPMorgan Chase primary unavailable ('+str(exc)+'), checking Built In')
            return backup()
    j.FETCHERS['oracle']=fetch
    return reset

def backup():
    jobs={}
    cities=[]
    for city in ['bengaluru','hyderabad','mumbai','pune','delhi','chennai']:
        base='https://builtin'+city+'.in'
        try:
            doc=j.http(base+'/company/jpmorgan-chase/jobs',want='text')
        except (j.FetchError,OSError):continue
        count=0
        for card in doc.split('href="/company/jpmorgan-chase"')[1:]:
            title=re.search(r'<a href="(/job/[\w-]+/(\d+))"[^>]*data-id="job-card-title"[^>]*>([^<]+)</a>',card)
            if not title:continue
            info=card[title.end():title.end()+2600]
            loc=re.search(r'fa-location-dot[^>]*></i>.*?<span[^>]*>([^<]+)</span>',info,re.S)
            age=re.search(r'(\d+)\s+(minute|hour|day|week)s? ago',info,re.I)
            if not loc or not age:continue
            days=int(age[1])*dict(minute=0,hour=0,day=1,week=7)[age[2].lower()]
            key='builtin-'+title[2]
            count+=1
            jobs.setdefault(key,j.mkjob(key,html.unescape(title[3]),html.unescape(loc[1]),base+title[1],age_days=days))
        if count:cities.append(city)
    if not jobs:raise j.FetchError('JPMorgan and backup boards unavailable')
    j.log('JPMorgan Chase backup: '+str(len(jobs))+' postings from '+', '.join(cities))
    return list(jobs.values())
