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
# Match each calendar cell to its accessible contribution count.
tips = dict(re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[^"]+)"[^>]*>\s*([\d,]+|No) contribution', calendar))
counts = {dt.date.fromisoformat(d): int(tips[k].replace(",","") if tips[k]!="No" else 0)
          for d,k in re.findall(r'<td[^>]*data-date="([0-9-]+)"[^>]*id="([^"]+)"',calendar)}
series = [counts[end-dt.timedelta(days=i)] for i in reversed(range(365))]
assert list(map(bool,series)) == active
mint, iris, gold, dim = "#65f4d1","#ad9aff","#ffba65","#afc2df"
def card(name,title,body,w=500,h=310):
    svg=f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<title>{title}</title>
<defs>
<linearGradient id="bg" x2="1" y2="1"><stop stop-color="#182845"/><stop offset="1" stop-color="#0a1225"/></linearGradient>
<linearGradient id="aurora" x2="0" y2="1"><stop stop-color="#66ffda"/><stop offset="1" stop-color="#8074fa"/></linearGradient>
<linearGradient id="ember" x2=".7" y2="1"><stop stop-color="#ffe08b"/><stop offset="1" stop-color="#ff6761"/></linearGradient>
</defs>
<style>
@keyframes rise{{from{{transform:scaleY(0)}}}}
@keyframes sweep{{from{{stroke-dasharray:0 100}}}}
@keyframes breathe{{50%{{opacity:.45}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@media (prefers-reduced-motion:no-preference){{
.bar{{transform-origin:0 209px;animation:rise .75s ease-out backwards}}
.arc{{animation:sweep 1.6s ease-out backwards}}
.fire{{animation:breathe 2.4s ease-in-out infinite}}
.orbit{{transform-origin:250px 150px;animation:spin 12s linear infinite}}
}}
</style>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="22" fill="url(#bg)" stroke="#304262"/>
<g font-family="Arial,sans-serif">{label(26,43,title,24,"white",700)}{body}</g></svg>"""
    ElementTree.fromstring(svg)
    Path(name+".svg").write_text(svg,encoding="utf8")

# One leading day followed by 52 complete seven-day periods.
weeks=[series[0]]+[sum(series[i:i+7]) for i in range(1,365,7)]
body=label(994,41,end.strftime("365 DAYS   /   %d %b %Y").upper(),16,mint,700,"end")
body+=label(26,138,f"{sum(series):,}",68,mint,700)+label(28,172,"Contributions",21,"white",600)
body+=label(28,210,f"{sum(active)} active days",18,dim)
for y in [85,147,209]:
    body+=f'<path d="M272 {y}H994" stroke="#314361" stroke-dasharray="4 6"/>'
for i,n in enumerate(weeks):
    height=124*n/max(1,max(weeks))
    x=272+i*13.7
    body+=f'<rect class="bar" style="animation-delay:{i*18}ms" x="{x:.1f}" y="{209-max(4,height):.1f}" width="9" height="{max(4,height):.1f}" rx="3" fill="{"url(#aurora)" if n else "#405578"}"><title>{n} contributions</title></rect>'
for i in range(0,53,13):
    body+=label(277+13.7*i,238,(end-dt.timedelta(days=364-i*7)).strftime("%d %b"),16,dim,400,"end" if i==52 else "middle")
card("activity","Weekly activity",body,1020,263)

body=label(473,41,"365 DAYS",14,gold,700,"end")
body+='<circle cx="250" cy="150" r="74" fill="#111a30" stroke="#493343" stroke-width="13"/><circle class="arc" cx="250" cy="150" r="74" fill="none" pathLength="100" stroke-dasharray="92 100" stroke-linecap="round" stroke="url(#ember)" stroke-width="7" transform="rotate(-75 250 150)"/><g class="orbit"><circle cx="250" cy="64" r="4" fill="#ffe6a5"/></g><path class="fire" fill="url(#ember)" d="M250 86 Q265 100 260 107 L265 103 C273 132 229 131 237 105 L242 110 Q251 99 250 86"/>'
def mid(x,y,t,size,c="white",weight=600):
    return label(x,y,t,size,c,weight,"middle")
body+=mid(250,174,current,49)+mid(250,199,"DAY" if current==1 else "DAYS",14,gold)
for x,n,t in [(82,sum(active),"Active days"),(418,best,"Best streak")]:
    body+=mid(x,158,n,37)+mid(x,193,t,17,dim)
body+=mid(250,260,"Current streak",21,gold)+mid(250,287,"Consecutive days with contributions",15,dim,400)
card("streak","Contribution streak",body)

items=sizes.most_common(5)
if len(sizes)>5:items.append(("Other",total-sum(n for _,n in items)))
body=mid(116,157,len(sizes),42)+mid(116,181,"languages",16,dim)
offset=0
for i,((lang,n),color) in enumerate(zip(items,[mint,iris,gold,"#65baff","#fc86b8","#bbc8db"])):
    pct=100*n/total
    body+=f'<circle class="arc" cx="116" cy="149" r="73" fill="none" transform="rotate(-90 116 149)" pathLength="100" stroke="{color}" stroke-width="19" stroke-dasharray="{pct:.5f} 100" stroke-dashoffset="{-offset:.5f}"/>'
    offset+=pct
    y=81+i*29
    body+=f'<circle cx="228" cy="{y-6}" r="5" fill="{color}"/>'+label(244,y,lang,17)+label(474,y,f"{pct:.1f}%",17,color,700,"end")
body+=label(26,284,"By code size across public projects, excluding forks",16,dim)
card("languages","Most used languages",body)
