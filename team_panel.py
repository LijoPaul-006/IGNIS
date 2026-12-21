import json,csv,html
from pathlib import Path
from urllib.parse import urlencode
def report_panel():
    d=json.loads(Path('data/scenarios/adaption-first/expanded_report.json').read_text())
    rows=d['rows']
    detail=''
    for i,r in enumerate(rows,1):
        link=html.escape(urlencode(r['scenario']))
        detail+=f"""<tr><td>{i} · row {r['source_row']}</td><td>{r['nearest']['ha']}</td><td>{r['risk']['ha']}</td><td>{r['team']['ha']}</td><td><a href="/?{link}&amp;pair=1">Replay ↗</a></td></tr>"""
    def summary(group):
        body=''
        for key,name in [('nearest','Nearest'),('risk','Risk-weighted'),('team','Coordinated')]:
            avg=lambda field:sum(r[key][field] for r in group)/len(group)
            out=sum(r[key]['extinction_min'] is not None for r in group)
            body+=f'<tr><td>{name}</td><td>{avg("ha"):.1f}</td><td>{avg("travel_m")/1000:.2f}</td><td>{avg("actions"):.1f}</td><td>{out}/{len(group)}</td></tr>'
        return '<table><tr><th>Policy</th><th>Mean ha</th><th>Mean km</th><th>Actions</th><th>Out by 8 h</th></tr>'+body+'</table>'
    local={}
    with open('reports/dispatch_11.csv') as file:
        for r in csv.DictReader(file):
            local.setdefault((r['seed'],r['weather']),{})[r['policy']]=dict(ha=int(r['area_ha']),travel_m=int(r['travel_m']),actions=int(r['actions']),extinction_min=None if r['extinction_min']=='active' else int(r['extinction_min']))
    return f"""<article id="cases-report" style="border-color:#477c74"><span class="win">ADAPTION AI · SYNTHETIC STRESS TEST</span>
<h2>{len(rows)} unique scenarios from {len(d['audit'])} generated rows</h2>
<p>Several responses contained lists. We extracted complete objects, validated five integer fields and removed one duplicate. All policies saw identical synthetic conditions. Cases share source rows and are not independent fire observations.</p>
{summary(rows)}
<p>Area counts every cell reached by fire. Extinction includes natural burnout. Travel totals include all crews. The coordinated policy limits travel and may leave distant units idle.</p>
<details><summary>View all cases and replay dispatch · hectares</summary><table><tr><th>Case · source</th><th>Nearest</th><th>Risk</th><th>Team</th><th>Risk vs team</th></tr>{detail}</table></details>
<p>Adaption dataset {html.escape(d['dataset'])} · Outcomes simulated by IGNIS.</p></article>
<article><span class="win">NILGIRIS · NEW SEEDS</span><h2>30 additional paired trials</h2>
{summary(list(local.values()))}
<p>Seeds 11–20 across three weather patterns with the original local ignition and wind. The coordinated policy trades fewer journeys for fewer extinguished fires in this set. <a href="/">Compare policies →</a></p></article>"""

def augmentation_panel():
    r=json.loads(Path('reports/augmentation.json').read_text())
    m=r['models']
    names={'base':'Local baseline','control':'Local + random','adaption':'Local + Adaption AI'}
    body=''.join(f"""<tr><td>{names[k]}</td><td>{v['n']}</td><td>{v['mae']:.1f}</td><td>{v['rmse']:.1f}</td></tr>""" for k,v in m.items())
    def interval(k):
        lo,hi=r[k]['ci']
        return f'{lo:+.1f} to {hi:+.1f} ha'
    return f"""<article id="adaption"><span class="win">ADAPTION AI · AUGMENTATION EXPERIMENT</span>
<h2>Does synthetic training data improve area estimates?</h2>
<p>Three identical Extra Trees regressors predicted eight-hour affected area under risk-weighted dispatch on the same {r['test']} unseen synthetic terrain seeds. Lower errors are better.</p>
<table><tr><th>Training set</th><th>Cases</th><th>MAE (ha)</th><th>RMSE (ha)</th></tr>{body}</table>
<p>Adaption reduced mean absolute error by {r['base']['gain']:.1f} ha versus the baseline. The 95% interval includes zero. Adding random cases produced the lowest error in this run.</p>
<details><summary>Experiment design and uncertainty</summary>
<p>Both larger training sets share the original 60 cases. We added 70 random cases to one and 70 Adaption scenarios to the other. IGNIS generated all labels. Inputs describe crew count, wind reversal and ignition distance from grid boundaries. No test terrain seed appeared in training.</p>
<p>Paired 95% bootstrap intervals for error reduction with Adaption, using 5,000 resamples of test cases and fixed trained models. Versus baseline {interval('base')}. Versus random expansion {interval('control')}. These intervals exclude training-set variability.</p>
<p>This experiment measures agreement with a simulator. Frontier uses separate US satellite observations.</p></details></article>"""

def targeted_panel():
    p=Path('reports/targeted.json')
    if not p.exists():
        pilot=Path('reports/pilot.json')
        if not pilot.exists():return ''
        r=json.loads(pilot.read_text())
        rows=''.join(f"<tr><td>{label}</td><td>{r[k]['steady']:.1f}</td><td>{r[k]['overall']:.1f}</td></tr>" for k,label in [('base','106 training cases'),('random','+24 random'),('old_steady','+24 prior Adaption')])
        return control_panel()+f"""<article><span class="win">PILOT · PRIOR ADAPTION DATA</span><h2>Steady wind was the hardest condition</h2>
<p>Across 480 validation simulations, steady wind produced the largest errors at every crew count. This pilot removes the original 24 steady-wind Adaption cases and tests the effect of adding them back. The new targeted batch has no published results yet.</p>
<table><tr><th>Training</th><th>Steady wind · {r['steady_n']}</th><th>All cases · {r['total']}</th></tr>{rows}</table>
<p>Mean absolute error in simulated hectares. Lower is better. Random expansion performed best in this pilot.</p></article>"""
    r=json.loads(p.read_text())
    a,b=r['overall'],r['steady_wind']
    def cell(group,k):
        return f"<td>{group['metrics'][k]['mae']:.1f}</td>"
    names={'current':'Original 130','random':'Extra random','steady':'Extra steady wind','adaption':'Adaption · steady wind'}
    rows=''.join(f'<tr><td>{name}</td>{cell(b,k)}{cell(a,k)}</tr>' for k,name in names.items())
    def result(group,key="current"):
        v=group['metrics'][key]
        lo,hi=v['ci']
        return f"{v['gain']:+.1f} ha (95% interval {lo:+.1f} to {hi:+.1f})"
    return f"""<article><span class="win">ADAPTION AI · TARGETED TRAINING</span>
<h2>Does targeting steady wind reduce prediction error?</h2>
<p>Across 480 validation simulations, all four crew counts had their largest errors when wind never reversed. Adaption supplied {r['n']} eligible new scenarios. Each expanded model adds the same number of cases to the original 130.</p>
<table><tr><th>Training</th><th>Steady wind · {b['n']}</th><th>All cases · {a['n']}</th></tr>{rows}</table>
<p>Adaption error reduction versus matched local steady-wind training, with paired 95% intervals. Steady wind {result(b,"steady")}. Overall {result(a,"steady")}. Both intervals include zero.</p><p>Mean absolute error in hectares for simulated eight-hour affected area. Lower is better. The steady-wind cases are a subset of the full test.</p>
<details><summary>Uncertainty and generation details</summary>
<p>Adaption error reduction versus original training with steady wind {result(b)}. Across all cases {result(a)}. Positive values favor augmentation. Intervals use 5,000 paired resamples of test cases with fixed models.</p>
<p>Adaption dataset {html.escape(r['dataset'])} · {len(r['audit'])} source rows · {r['extracted']} distinct valid scenarios before filtering for steady wind and unused seeds. IGNIS supplied outcome labels using risk-weighted dispatch. All test seeds were excluded from training and validation. These are simulated outcomes only.</p></details></article>"""

def control_panel():
    p=Path('reports/local_controls.json')
    if not p.exists():return ''
    r=json.loads(p.read_text())
    a,b=r['overall'],r['steady_wind']
    names={'current':'Existing model · 130','random':'+72 local random','steady':'+72 local steady wind'}
    rows=''.join(f"<tr><td>{label}</td><td>{b['metrics'][k]['mae']:.1f}</td><td>{a['metrics'][k]['mae']:.1f}</td></tr>" for k,label in names.items())
    gain=100*b['metrics']['steady']['gain']/b['metrics']['current']['mae']
    return f"""<article><span class="win">LOCAL CONTROLS · TARGETED ADAPTION RESULTS PENDING</span>
<h2>{gain:.1f}% lower error in steady wind with local augmentation</h2>
<p>After a 480-case validation run identified steady wind as the hardest condition, we compared two local expansions of the same training set. The original 130 cases include 70 prior Adaption scenarios.</p>
<table><tr><th>Training cases</th><th>Steady wind · {b['n']}</th><th>All cases · {a['n']}</th></tr>{rows}</table>
<p>Mean absolute error in hectares for simulated area after eight hours. Lower is better. The new Adaption batch has not contributed any cases to this comparison.</p></article>"""

def blend_panel():
    data=json.loads(Path('reports/blend.json').read_text())
    def table(key,sub):
        a,b=data[key],data[sub]
        names={'Local':'63 local','Adaption':'63 Adaption','Mixed':'32 local + 31 Adaption','Combined':'63 local + 63 Adaption','Local126':'126 local','Average':'Average of two predictions'}
        rows=''.join(f"""<tr class="method-{k}"><td>{name}</td><td>{b[k]['mae']:.2f}</td><td>{a[k]['mae']:.2f}</td></tr>""" for k,name in names.items())
        return f"""<table><tr><th>Added training data</th><th>Steady wind · {b['Local']['n']}</th><th>All · {a['Local']['n']}</th></tr>{rows}</table>"""
    return f"""<article class="trial"><small>FIELD NOTES / 02 &nbsp; · &nbsp; AUGMENTATION</small>
<h2>What happens when we train on both?</h2>
<p>On 600 new simulations, combining both sets reduced error compared with adding 63 cases from either source. Adding 126 local cases gave the lowest overall error.</p>
{table('fresh','fresh_steady')}
<p>Mean absolute error in hectares after eight simulated hours. Lower is better. Every model starts with the same 130 cases, including 70 earlier Adaption scenarios.</p>
<details><summary>Original benchmark and method</summary>{table('overall','steady_wind')}
<p>Each fit uses 240 trees. Mixed training uses one fixed random sample. The averaging method takes the mean of the two 63-case models’ predictions. For the fresh test, the combined model had 5.22 ha more error than 126 local additions (paired 95% bootstrap interval 0.56 to 9.94 ha, fixed training sets). The steady-wind subset alone was inconclusive. These results measure simulator agreement only.</p></details></article>"""

def tuning_panel():
    d=json.loads(Path('reports/tune.json').read_text())
    a,b=d['overall'],d['steady']
    names={'Local126_original':'126 local · original','Combined_original':'Combined · original','Local126_tuned':'126 local · tuned','Combined_tuned':'Combined · tuned'}
    rows=''.join(f"<tr class='method-{k.split('_')[0]}'><td>{name}</td><td>{b[k]['mae']:.2f}</td><td>{a[k]['mae']:.2f}</td></tr>" for k,name in names.items())
    ref=a['Local126_original']
    tuned=a['Local126_tuned']
    lo,hi=tuned['ci']
    return f"""<article class="trial" id="adaption"><small>FIELD NOTES / 01 · MODEL TUNING</small>
<h2>Can the combined model beat 126 local additions?</h2>
<p>It reduced average error by {100*ref['gain']/ref['mae']:.1f}% against the original local model. After tuning both, the local model led by {abs(tuned['gain']):.2f} ha. The difference was inconclusive.</p>
<table><tr><th>Training</th><th>Steady wind · {b['n']}</th><th>All · {a['n']}</th></tr>{rows}</table>
<p>Mean absolute error in hectares for eight-hour simulated area. Lower is better. Both models start with 130 cases including 70 previous Adaption examples. Combined adds 63 targeted Adaption and 63 local cases. The comparator adds 126 local cases.</p>
<details><summary>How we selected and tested the models</summary><p>We tested 24 configurations per training set on 500 validation simulations. Both selected 240 extremely randomized trees with at least three cases per leaf. New inputs estimate crew proximity and room for spread before and after wind reversal.</p>
<p>On the separate test set, the combined model’s error reduction versus tuned local had a paired 95% bootstrap interval of {lo:+.2f} to {hi:+.2f} ha across 5,000 resamples. This measures test-case variation for fixed models. These estimates apply to the simulator only.</p></details></article>"""
