from pathlib import Path
import html
page=Path('blackout_view.html').read_text().replace('__PAYLOAD__',Path('mission/frames.json').read_text())
Path('mission/Blackout.html').write_text(page)
for name in ('index','forecast'):
    path=Path('frontend',name+'.html')
    s=path.read_text()
    if 'href="/forecast#blackout"' not in s:
        s=s.replace('<i>Simulation','<a href="/forecast#blackout">Blackout</a><i>Simulation')
    if name=='forecast':
        start='<!--mission-start-->'
        end='<!--mission-end-->'
        if start in s:s=s.split(start)[0]+s.split(end)[1]
        frame=start+'<iframe hidden id="mission" title="The Blackout" style="width:100%;height:calc(100dvh - 80px);border:0" srcdoc="'+html.escape(page)+'"></iframe>'+end
        s=s.replace('<main>',frame+'<main>',1)
        assert start in s
        if "getElementById('mission')" not in s:
            s=s.replace(" document.querySelector('#history').hidden=!hist"," document.getElementById('mission').hidden=key!=='blackout'\n document.querySelector('main').hidden=key==='blackout'\n document.querySelector('#history').hidden=!hist").replace("hist||key==='adaption'?","hist||key==='blackout'||key==='adaption'?")
    path.write_text(s)
