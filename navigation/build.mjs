import {build} from 'esbuild'
import {readFileSync,writeFileSync} from 'node:fs'
const {outputFiles}=await build({entryPoints:['taskbar.jsx'],bundle:true,minify:true,jsx:'automatic',target:'es2020',write:false,outfile:'taskbar.js',legalComments:'eof'})
const file=ext=>outputFiles.find(f=>f.path.endsWith(ext))
const script='<script defer src="data:text/javascript;base64,'+Buffer.from(file('.js').contents).toString('base64')+'"></script>'
for(const name of ['index.html','forecast.html','style.css']){
 const path='../frontend/'+name
 let s=readFileSync(path,'utf8')
 if(name.endsWith('.css'))s=s.split('/* RubberSegment */')[0].trimEnd()+'\n/* RubberSegment */\n'+file('.css').text
 else s=s.replace(/<script defer src="data:text\/javascript;base64,[^"]+"><\/script>\n?/,'').replace('<body ',script+'\n<body ')
 writeFileSync(path,s)
}
// Standalone reports use the same component bundle without the top navigation.
const fragment='<!--segment:start--><style>'+file('.css').text+'</style>'+script+'<!--segment:end-->'
for (const name of ['blackout_view.html','intelligence_view.html']){
 const path='../'+name
 const html=readFileSync(path,'utf8').replace(/<!--segment:start-->.*?<!--segment:end-->/s,'')
 writeFileSync(path,html.replace('</html>',fragment+'</html>'))
}
