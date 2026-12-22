import json
from pathlib import Path
read=lambda name:json.loads(Path(name).read_text())
d=read('reports/lab.json'); dup=read('reports/duplicates.json')
a=d['audit'];t=d['test']
def table(headers,rows):
    return '<article><table><tr>'+''.join(f'<th>{h}</th>' for h in headers)+'</tr>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</table></article>'
report=table(['Split','Tiles','Repeated','Masked cells¹','Cells used'],[[k,*[f'{v[x]:,}' for x in ('tiles','repeated','excluded','rows')]] for k,v in a.items()])
report+=f"""<p>¹ Exact matches across five channels (including target) were removed from training before filtering. Masked cells have unknown labels or nonfinite environmental data. Up to 48 valid cells sampled per training tile. Validation and test retain original rows. Repeated tiles within the test set: {dup['test'].get('test',0)}.</p>
<h2>Validation · gradient boosting</h2><p>65 trees per run · 11 spatial and environmental features · Threshold tuned for F1 on validation. AP is average precision at 0.001 score resolution.</p>"""
report+=table(['Configuration','Cutoff','Precision','Recall','F1','AP'],[[('✓ ' if k==d['selected'] else '')+k,f"{v['cut']/1000:.3f}",*[f'{v[x]:.4f}' for x in ('precision','recall','f1','ap')]] for k,v in d['scores'].items()])
front=read('reports/frontier.json')
ft=front['test']
tiles=read('reports/frontier_tiles.json')
assert sum(ft[k] for k in ('tp','fp','tn','fn'))==a['test']['rows']
report+='<h2>Test · same 6,727,699 valid cells</h2>'+table(['Model','Precision','Recall','F1','False alarms','Missed'],[[k,*[f'{v[x]:.4f}' for x in ('precision','recall','f1')],f"{v['fp']:,}",f"{v['fn']:,}"] for k,v in [('Spatial frequency',read('frontend/results.json')['stats']['test']),('Boosted trees',t),('Frontier',ft)]])
report+=f"""<p>Boosted model · {t['tp']:,} true positives · {t['tn']:,} true negatives · AP {t['ap']:.4f}. Slightly higher F1 with lower recall. Dispatch uses spatial frequency. These are exploratory comparisons on a previously examined US test split.</p>"""
from team_panel import report_panel as panel
import csv
with open('reports/nilgiris.csv') as trials:
    runs=list(csv.DictReader(trials))
def mean(key):
    return sum(int(r[key]) for r in runs)/len(runs)
wins=sum(int(r['saved_ha'])>0 for r in runs)
losses=sum(int(r['saved_ha'])<0 for r in runs)
validation=f"""<article><span class="win">FRONTIER · NEXT-DAY FIRE DETECTION</span>
<h2>{ft['f1']:.4f} test F1 · {ft['recall']:.1%} recall · {ft['precision']:.1%} precision</h2>
<p>Compared with the original boosted trees, Frontier detected {ft['tp']-t['tp']:,} more fire cells and flagged {ft['fp']-t['fp']:,} more non-fire cells. Average precision changed from {t['ap']:.4f} to {ft['ap']:.4f}.</p>
<p>We sampled up to 128 cells within three pixels of prior fire and 32 farther away per training tile. The 95-tree model used {front['rows']:,} samples and 16 features. Validation F1 reached {front['eval']['f1']:.4f} at a score cutoff of {ft['cut']/1000:.3f}. Scores are uncalibrated.</p>
<p>Removing 40 repeated test tiles gives Frontier F1 of {ft['unique']['f1']:.4f}. The full comparison below retains those tiles for consistency. This US benchmark does not establish accuracy in India.</p>
<a href="#historical">Compare forecast maps →</a></article><h2>Original training audit</h2>"""+report

from team_panel import augmentation_panel, targeted_panel
from team_panel import blend_panel, tuning_panel
report=tuning_panel()+blend_panel()+targeted_panel()+augmentation_panel()+panel()+f'''<article><span class="win">DODDABETTA · SIMULATION</span><h2>{len(runs)} matched trials on the Nilgiris grid</h2>
<p>Risk weighting reduced affected area in {wins} runs and increased it in {losses}. Average reduction {mean('saved_ha'):.1f} ha. Crews travelled {mean('risk_travel_m')/1000:.2f} km versus {mean('nearest_travel_m')/1000:.2f} km for nearest response.</p>
<p>Ten seeds × steady, drying and rainy conditions. Fixed origin (22, 32), four crews, 20 km/h eastward wind reversing at three hours. Elevation and land cover are observed. Fire activity is simulated. <a href="/">Replay the local scenario →</a></p></article>'''
p=Path('frontend/forecast.html')
s=p.read_text()
marker='<h1 id="historical">Next-day fire activity</h1>'
lab=Path('frontend/lab.inc').read_text().replace('<div id="report"></div>',report).replace('<div id="validation"></div>',validation)
p.write_text(s.split('<!--lab-start-->')[0]+'<!--lab-start-->'+lab+'<div id="history">'+marker+s.split(marker,1)[1].split('<!--scores-->')[0]+'<!--scores--><script type="application/json" id="frontier">'+json.dumps(dict(metrics=ft,tiles=tiles))+'</script><!--end-scores-->'+s.split('<!--end-scores-->')[1])
