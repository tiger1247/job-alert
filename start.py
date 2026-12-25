"""First-run preferences and local dashboard for Job Alert."""
import argparse
import concurrent.futures
from datetime import datetime
import hashlib
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request
import webbrowser

APP = Path(__file__).resolve().parent
HOME = Path(os.environ.get("JOB_DASHBOARD_HOME") or Path.home()/".job-alert-dashboard").resolve()
PROFILE = HOME/"preferences.json"
REV = "fdca373e57baea80aebeb22ed9ecb1439efde46e"
HASHES = {
    "job_alert.py": "ae2f6a8e015772f6e5626675e5117200b51d63a330fd9cb0860c70b5e6099a54",
    "companies.json": "11cf1d02bf10e6e29cd5b002b9d06b17240f1398f0006614be0a42816cb56931",
}


def write(path, content):
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def ask_list(prompt):
    while True:
        values = list(dict.fromkeys(x.strip() for x in input(prompt).split(",") if x.strip()))
        if values and all(any(c.isalnum() for c in x) for x in values):
            return values
        print("Please enter one or more values. Separate alternatives with commas.")


def setup():
    print("\nSet up your search. All three answers are required.")
    while True:
        try:
            years = float(input("1. Years of experience (0 for a fresher, decimals allowed): "))
            if 0 <= years <= 80:
                break
        except ValueError:
            pass
        print("Enter a number between 0 and 80.")
    roles = ask_list("2. Roles or job title keywords, separated by commas: ")
    while True:
        places = ask_list("3. Cities, countries or Remote, separated by commas (Anywhere for no filter): ")
        if len(places)==1 or "anywhere" not in [x.lower() for x in places]:
            break
        print("Use Anywhere alone or enter specific places.")
    profile = dict(years=years, roles=roles, places=places)
    write(PROFILE, json.dumps(profile, ensure_ascii=False, indent=2))
    return profile


def scanner():
    folder = HOME/REV
    folder.mkdir(exist_ok=True)
    need = [name for name,digest in HASHES.items() if not (folder/name).exists()
            or hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest]
    if need:
        print("\nThis dashboard uses the third-party Python scanner at")
        print("https://github.com/perryvegehan/job-alert/tree/"+REV)
        print("It will download job_alert.py and companies.json to your local app folder.")
        if input("Download, verify and use this scanner? [y/N] ").strip().lower() not in {"y","yes"}:
            raise SystemExit("Setup paused. Run again to continue.")
        for name in need:
            url = f"https://raw.githubusercontent.com/perryvegehan/job-alert/{REV}/{name}"
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read(2_000_000)
            if hashlib.sha256(data).hexdigest()!=HASHES[name]:
                raise SystemExit("Unexpected scanner file. Download rejected.")
            (folder/name).write_bytes(data)
    os.environ["JOB_ALERT_HOME"] = str(HOME)
    spec = importlib.util.spec_from_file_location("job_alert",folder/"job_alert.py")
    j = importlib.util.module_from_spec(spec)
    sys.modules["job_alert"] = j
    spec.loader.exec_module(j)
    j.DIRECTORY_URL = ""
    directory = json.loads((folder/"companies.json").read_text(encoding="utf-8"))
    by_name = {c["name"]:c for c in directory["companies"]}
    boards = json.loads((APP/"boards.json").read_text(encoding="utf-8"))
    return j,[by_name[n] for n in boards["include"]]+boards["additional"]


def configure(j, profile):
    years = profile["years"]
    places = profile["places"]
    locations = [] if places[0].lower()=="anywhere" else places
    p = dict(roles=profile["roles"],role_label=profile["roles"][0],locations=locations,level="personal")
    skip = []
    if years < 3:
        skip += ["senior","sr","lead","principal","staff","director","head"]
    if years >= 3:
        skip += ["fresher","intern","internship","entry level","graduate","junior"]
    j.LEVELS["personal"] = dict(label="Your experience",skip=skip,max_years=years)
    # Restrict remote-only and global searches only by the user's explicit keywords.
    india = bool(locations) and all(x.lower() in j.INDIA_PLACES or x.lower()=="ncr" for x in locations)
    j.country_hint = lambda profile: "IND" if india else None
    j.TIMEOUT = 18
    j.MAX_DETAIL_FETCHES = 6
    j.WORKDAY_MAX_PAGES = 2
    return p,india


def render(profile,jobs,companies):
    data = dict(jobs=jobs,companies=companies,stamp=datetime.now().strftime("%d %b, %I:%M %p"),
                locations=[] if profile["places"][0].lower()=="anywhere" else profile["places"])
    years = profile["years"]
    label = f"{years:g} year" + ("" if years==1 else "s") + " of experience"
    fields = {"__ROLES__":html.escape(" · ".join(profile["roles"])),
              "__PROFILE__":html.escape(", ".join(profile["places"])+" · "+label),
              "__DATA__":json.dumps(data,ensure_ascii=False).replace("<",r"\u003c")}
    template = (APP/"dashboard.html").read_text(encoding="utf-8")
    write(HOME/"results.html",re.sub("__ROLES__|__PROFILE__|__DATA__",lambda m:fields[m[0]],template))


def scan(j, boards, profile, prefs, feeds):
    state = j.load_state()
    jobs, sources, visited = [], [], set()
    def check(c):
        try:
            return j.run_checks([c],prefs,14,state,False)[0]
        except Exception as exc:
            return dict(name=c["name"],jobs=[],error=str(exc))

    print(f"Checking {len(boards)} companies. This can take several minutes.",flush=True)
    with concurrent.futures.ThreadPoolExecutor(1) as slow, concurrent.futures.ThreadPoolExecutor(5) as fast:
        tasks = {}
        for i,c in enumerate(boards):
            url = j.company_urls(c)[0]
            pool = slow if j.detect_source(url)["ats"]=="workday" else fast
            tasks[pool.submit(check,c)] = (i,c,url)
        for done,task in enumerate(concurrent.futures.as_completed(tasks),1):
            i,c,url = tasks[task]
            result = task.result()
            backup = c["name"]=="JPMorgan Chase" and getattr(feeds,"used_backup",False)
            status = "Retry" if result.get("error") else "Backup" if backup else "Direct"
            before = len(jobs)
            for row in result["jobs"]:
                loc = row["location"]
                tags = [place for place in prefs["locations"] if j.strict_place_match(loc,[place])]
                if prefs["locations"] and not tags:
                    continue
                if not row["url"].startswith("https://") or row["url"] in visited:
                    continue
                visited.add(row["url"])
                people = []
                region = " ".join(prefs["locations"][:1])
                for text,role in [("People in your role",prefs["roles"][0]),("Recruiters","recruiter")]:
                    query = urllib.parse.quote(f"{c['name']} {role} {region}".strip())
                    people.append([text,"https://www.linkedin.com/search/results/people/?keywords="+query])
                jobs.append(dict(name=c["name"],t=row["title"],l=loc or "Location unavailable",
                                 u=row["url"],age=j.age_label(row),h=row["age_h"],people=people,
                                 backup=backup,tags=tags))
            sources.append(dict(name=c["name"],u=url,group="Core boards" if i<57 else "More boards",
                                n=len(jobs)-before,status=status))
            if done%10==0 or done==len(boards):
                print(f"{done}/{len(boards)} checked | {len(jobs)} matches",flush=True)
    j.save_state(state)
    jobs.sort(key=lambda x:(not any(j.has_phrase(x["t"],r) for r in prefs["roles"]),
                            x["h"] if x["h"] is not None else 1e6,x["name"]))
    render(profile,jobs,sources)
    print(f"Unavailable boards: {sum(x['status']=='Retry' for x in sources)}")
    return visited


def main():
    parser = argparse.ArgumentParser(description="Job Alert dashboard")
    parser.add_argument("--setup",action="store_true",help="Replace your search preferences")
    parser.add_argument("--watch",action="store_true",help="Repeat every 30 minutes until closed")
    parser.add_argument("--no-open",action="store_true",help="Do not open a browser")
    args = parser.parse_args()
    HOME.mkdir(parents=True,exist_ok=True)
    # Created by Rishav
    print("Job Alert")
    if args.setup or not PROFILE.is_file():
        profile = setup()
    else:
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    print("Preferences saved locally. Run with --setup to change them.")
    j,boards = scanner()
    prefs,india = configure(j,profile)
    import feeds
    reset = feeds.install(india)
    known = None
    while True:
        reset()
        urls = scan(j,boards,profile,prefs,feeds)
        path = HOME/"results.html"
        print("Dashboard:",path)
        if known is None:
            if not args.no_open:
                webbrowser.open(path.as_uri())
            known = set()
        elif urls-known:
            j.notify_desktop("Job Alert",f"{len(urls-known)} new matches. Refresh your dashboard.")
        known.update(urls)
        if not args.watch:
            break
        print("Next check in 30 minutes. Press Ctrl+C to stop.",flush=True)
        time.sleep(1800)


if __name__=="__main__":
    try:
        main()
    except (EOFError,KeyboardInterrupt):
        print("\nStopped.")
    except (ValueError,OSError) as exc:
        raise SystemExit(f"Unable to finish: {exc}. Check your connection or run with --setup.") from exc
