import datetime as dt, json, os, re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

def get(path):
    headers = {}
    if path.startswith("https://api.github.com/") and os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    with urlopen(Request(path, headers=headers), timeout=35) as response:
        return response.read().decode()

calendar = get("https://github.com/users/royalvamsi/contributions")
days = {dt.date.fromisoformat(d): int(level) > 0 for d, level in
        re.findall(r'<td[^>]*data-date="([0-9-]+)"[^>]*data-level="(\d)"', calendar)}
end = max(days)
active = [days[end - dt.timedelta(days=i)] for i in reversed(range(365))]
run = best = 0
for day in active:
    run = run + 1 if day else 0
    best = max(best, run)
current = run
if not active[-1]:
    for day in reversed(active[:-1]):
        if not day:
            break
        current += 1

repos = json.loads(get("https://api.github.com/users/royalvamsi/repos?per_page=100&type=owner"))
urls = [r["languages_url"] for r in repos if not r["fork"] and not r["private"] and r["name"] != "royalvamsi"]
sizes = Counter()
with ThreadPoolExecutor(4) as pool:
    for body in pool.map(get, urls):
        sizes.update(json.loads(body))
total = sum(sizes.values())
assert total and len(days) >= 365
print(end, current, best, sum(active), sizes.most_common(6))

def label(x,y,value,size=17,color="#dbe5fa",weight=400,anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'

def card(name,title,content):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="500" height="244" viewBox="0 0 500 244">
<title>{title}</title><rect width="500" height="244" rx="18" fill="#101b32"/>
<g font-family="Arial, sans-serif">{label(24,40,title,23,"#62e7cf",700)}{content}</g></svg>"""
    ElementTree.fromstring(svg)
    Path(name+".svg").write_text(svg, encoding="utf8")

body = ""
for x,n,t in [(88,current,"Current streak"),(250,best,"Best streak"),(412,sum(active),"Active days")]:
    body += label(x,125,n,46,"#ffffff",700,"middle")+label(x,157,t,17,"#c1d2f2",400,"middle")
body += label(250,217,"Days  ·  Last 365 days through "+end.strftime("%d %b %Y"),15,"#a5b6d6",400,"middle")
card("streak","Contribution streak",body)
items = sizes.most_common(5)
if len(sizes)>5:
    items.append(("Other",total-sum(v for _,v in items)))
body = ""
x = 24
for i,((lang,n),color) in enumerate(zip(items,["#62e7cf","#9d96ff","#ffbe70","#72b7ff","#ff93ae","#aab7ca"])):
    width = 452*n/total
    body += f'<rect x="{x}" y="64" width="{width}" height="13" fill="{color}"/>'
    x += width
    a,b = 24+230*(i%2),114+31*(i//2)
    body += f'<circle cx="{a+5}" cy="{b-6}" r="5" fill="{color}"/>'
    body += label(a+18,b,lang,16)+label(a+211,b,f"{100*n/total:.1f}%",16,color,600,"end")
body += label(24,217,"By code size  ·  Public projects excluding forks",15,"#a5b6d6")
card("languages","Most used languages",body)
