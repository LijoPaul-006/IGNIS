from pathlib import Path
import json,html
from urllib.parse import urlencode
from backend.engine import simulate
folder=Path('data/scenarios/adaption-first')
def panel():
    if not (folder/'report.json').exists():
        if not (folder/'job.json').exists():return ''
        uid=html.escape(json.loads((folder/'job.json').read_text())['id'])
        return f'<article id="adaption"><h2>Adaption AI · Awaiting results</h2><p>12 scenarios requested · Dataset {uid}</p><p>Reload to check for validated results. Local batches below are separate.</p></article>'
    d=json.loads((folder/'report.json').read_text())
    assert d['dataset']==json.loads((folder/'job.json').read_text())['id']
    rows=d['rows']
    detail=''
    for i,row in enumerate(rows,1):
        s=row['scenario']
        r=simulate(s)
        for k in ['nearest','risk']:
            f=r[k][-1]
            assert row[k]==dict(ha=f['area'],travel_m=f['travel']*100,actions=f['used'],extinction_min=None if f['active'] else 10*(len(r[k])-1))
        delta=row['nearest']['ha']-row['risk']['ha']
        assert delta==row['saved_ha']
        detail+=f"""<tr><td><a href="/?{html.escape(urlencode(s))}">Replay {i} ↗</a></td><td>{s['units']}</td><td>{s['wind']}°</td><td>{row['nearest']['ha']:,}</td><td>{row['risk']['ha']:,}</td><td>{delta:+}</td></tr>"""
    n=len(rows)
    diff=[r['saved_ha'] for r in rows]
    def totals(k):
        return ' · '.join(f"{sum(r[k][v] for r in rows)/n/u:,.1f} {label}" for v,u,label in [('ha',1,'ha'),('travel_m',1000,'km'),('actions',1,'actions')])
    return f"""<article id="adaption" style="border-color:#477c74;scroll-margin:20px"><span class="win">ADAPTION AI　 /　 SYNTHETIC BENCHMARK</span>
<h2>{n} paired scenarios · {sum(diff)/n:+.1f} ha mean reduction</h2>
<p>Risk-weighted dispatch affected less area in {sum(x>0 for x in diff)} runs, more in {sum(x<0 for x in diff)} and tied in {diff.count(0)}. Each pair uses the same ignition, wind, crews and terrain seed. Positive differences favor risk weighting.</p>
<p>Average nearest response　{totals('nearest')}<br>Average risk response　{totals('risk')}</p>
<details open><summary>Replay scenarios · affected hectares at 8 hours or earlier extinction</summary><table><tr><th>Case</th><th>Crews</th><th>Wind</th><th>Nearest</th><th>Risk</th><th>Δ ha</th></tr>{detail}</table></details>
<p>Dataset {html.escape(d['dataset'])} · {d['rejected']} rejected · {d['duplicates']} duplicates. Adaption generated inputs. IGNIS simulated outcomes.</p></article>"""
