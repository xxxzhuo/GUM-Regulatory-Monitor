const $=id=>document.getElementById(id),root=$('root'),panel=$('panel')
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const paths=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M4 3h16v18H4z M8 8h8 M8 12h8 M8 16h5','M3 5h18v14H3z M3 6l9 7 9-7','M3 12h5l3-8 4 16 3-8h3','M3 6h8m4 0h6M3 18h4m4 0h10M13 4v4M9 16v4M3 12h14m3 0h1M18 10v4','M12 3L2 20h20zM12 9v4m0 3v1','M5 12l5 5L20 6','M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M12 7v5l3 2','M3 12a9 9 0 0 1 15-7l2 2m0-5v5h-5M21 12A9 9 0 0 1 6 19l-2-2m0 5v-5h5']
const icon=n=>'<svg width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[n]+'"/></svg>'
let s,view=0,page=0,q='',reg='',level='',line='',status='',from='',to='',current,poll,timer
const regs=['MPFA','IA','SFC','AMCM'],levels=['High','Medium','Low'],states=['Pending','Escalated','Approved','Dismissed'],lines=['MPF','ORSO','Insurance & benefits','Macau']
const names=['Dashboard','Regulatory Updates','Alert Digest','Sources','Model settings','Activity log','Backtest','Time saved']
const opts=(ls,v)=>ls.map(x=>'<option '+(v===x?'selected':'')+'>'+esc(x)+'</option>').join('')
const select=(id,ls,v,t)=>'<select id="'+id+'" aria-label="'+esc(t||id)+'">'+(t?'<option value="">'+t+'</option>':'')+opts(ls,v)+'</select>'
const btn=(act,t,cls='',dis=false)=>'<button class="'+cls+'" data-act="'+act+'" '+(dis?'disabled':'')+'>'+t+'</button>'
const chip=x=>!x?'<span class="state">Unrated</span>':'<span class="chip '+esc(x)+'">'+esc(x)+'</span>'
const tag=x=>'<span class="reg '+esc(x)+'">'+esc(x)+'</span>'
const link=x=>'<a href="'+esc(x.url)+'" target="_blank" rel="noopener noreferrer">Original ↗</a>'
const heading=(title,sub,act='')=>'<div class="flex space"><div><h1>'+title+'</h1><p class="muted">'+sub+'</p></div>'+act+'</div>'
function toast(t){clearTimeout(timer);let el=$('toast');(panel.open?panel:document.body).appendChild(el);el.textContent=t;el.style.display='block';timer=setTimeout(()=>el.style.display='none',4900)}
async function api(path,d){
 if(rehearsal)return offlineApi(path,d)
 let r=await fetch('api/'+path,d===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-GUM':'1'},body:JSON.stringify(d)})
 let v=await r.json();if(!r.ok)throw Error(v.error);return v
}
async function load(){
 clearTimeout(poll);s=await api('state')
 $('activity').textContent=s.progress||'HKT  /  '+(s.runs[0]?.ts||'').slice(0,16).replace('T',' ')
 $('sync').innerHTML=icon(8)+' Sync sources';$('sync').disabled=!!s.progress
 $('model').textContent=s.config.provider=='local'?'MiniLM · Local':'Auto on sync · '+s.config.model
 if(rehearsal){
 document.body.classList.add('replay')
 $('activity').textContent='Offline replay · 18 Dec 2026 · temporary edits'
 $('sync').textContent='Reset replay'
 $('model').textContent='Saved analysis · offline'
 document.querySelector('.bottom small').textContent='Isolated replay'
 }
 draw()
 if(s.progress)poll=setTimeout(()=>load().catch(e=>toast(e.message)),1800)
}
function draw(){
 document.querySelector('nav').innerHTML=[0,1,2,6,3,4,5,7].map(i=>(i==3?'<div class="caps">Workspace</div>':'')+btn('v'+i,icon(i==5?7:i)+names[i],view===i?'on':'')).join('')
 $('crumb').textContent='GUM  /  '+names[view]
 if(rehearsal)document.querySelector('[data-act=v4]').lastChild.textContent=' Analysis method'
 if(view===0)dashboard()
 else if(view===1)feed()
 else [digest,sources,settings,activity,backtest,valuePage][view-2]()
}
function dayAt(day,delta=0){
 return new Date(Date.parse(day+'T00:00:00Z')+delta*86400000).toISOString().slice(0,10)
}
const today=()=>rehearsal?'2026-12-18':new Date(Date.now()+28800000).toISOString().slice(0,10)
const shortDay=d=>new Date(d+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'})
const stamp=v=>v?v.slice(5,16).replace('T',' ')+' HKT':'No successful run'
function dashboard(){
 const end=today(),start=dayAt(end,-29)
 const days=Array.from({length:30},(_,i)=>dayAt(start,i))
 const series=days.map(d=>s.rows.filter(x=>x.day===d))
 const peak=Math.max(1,...series.map(a=>a.length))
 const recent=series.flat()
 const cards=[['New today',series.at(-1).length,'Published '+shortDay(end),1],['High impact',s.rows.filter(x=>x.level==='High').length,'All recorded notices',5],['Pending review',s.rows.filter(x=>x.status==='Pending').length,'Awaiting a decision',7],['Last 30 days',recent.length,shortDay(start)+' – '+shortDay(end),3]]
 const success=r=>regs.includes(r.reg)&&/^(Checked|Check depth|IA mail )/.test(r.status)&&!r.status.includes('FAILED')
 const successful=s.successes?[...s.successes].sort((a,b)=>b.ts.localeCompare(a.ts)):s.runs.filter(success)
 const last=successful[0]
 const bars=series.map((a,i)=>{
  const h=a.filter(x=>x.level==='High').length
  const desc=shortDay(days[i])+' · '+a.length+' notices · '+h+' High'
  return '<button class="daybar" title="'+desc+'" aria-label="'+desc+'" data-act="day'+days[i]+'"><span>'+(a.length||'')+'</span><svg viewBox="0 0 10 100" preserveAspectRatio="none"><rect x="1" y="'+(100-100*a.length/peak)+'" width="8" height="'+100*(a.length-h)/peak+'" fill="#20957e"/><rect x="1" y="'+(100-100*h/peak)+'" width="8" height="'+100*h/peak+'" fill="#d56153"/></svg><small>'+(i%7===0?shortDay(days[i]):'')+'</small></button>'
 }).join('')
 const sources=regs.map(r=>{
  const run=s.runs.find(x=>x.reg===r),ok=successful.find(x=>x.reg===r)
  const rows=s.rows.filter(x=>x.reg===r)
  const state=run?.status.includes('FAILED')?'Failed':r==='IA'?'Partial':rehearsal?'Replay':run?.status.startsWith('Partial text')?'Partial text':run?.status.startsWith('Checked')?'Checked':run?.status.startsWith('Check depth')?'Check depth':'Snapshot'
  return '<div class="sourceLine">'+tag(r)+'<div><b>'+state+'</b><small>'+rows.length+' notices · '+(rehearsal?'Saved index':stamp(ok?.ts))+'</small></div><i class="'+(state==='Failed'?'bad':state==='Checked'?'ok':'partial')+'"></i></div>'
 }).join('')
 root.innerHTML=heading('Dashboard',(rehearsal?'Index replay · ':'Hong Kong · ')+shortDay(end)+' '+end.slice(0,4),btn('v1','View updates →','primary'))+
 '<div class="grid metrics">'+cards.map(([title,n,sub,k],i)=>btn('card'+i,'<span class="ico '+['','High','Medium',''][i]+'">'+icon(k)+'</span>'+title+'<strong>'+n+'</strong><small>'+sub+'</small>','card')).join('')+'</div>'+
 '<div class="overview"><section class="box pad"><div class="flex space"><h2>Regulatory activity</h2><small>30 days · by publication date</small></div><div class="legend"><i></i>Other updates <i></i>High impact</div><div class="chart">'+bars+'</div><small>Select a day to inspect its notices.</small></section>'+
 '<section class="box pad"><div class="flex space"><h2>Collection status</h2>'+btn('v3','Details ↗','link')+'</div>'+sources+'<small>'+(rehearsal?'Replay through 18 Dec 2026 · no live sync':last?'Last success · '+stamp(last.ts):'No successful live collection yet')+'</small></section></div>'+
 '<div class="lenses">'+['AI include','AI archive','Needs review','Pending source','Priority review'].map((t,i)=>btn('lens'+i,t+' · '+s.rows.filter(x=>focusMatch(x,t)).length)).join('')+'</div>'+focusCase()+'<div class="flex space"><h2>Latest updates</h2>'+btn('v1','All '+s.rows.length+' notices →','link')+'</div><div id="table" class="box"></div>'
 table(true)
}
const businessTeams=['Consultants','Compliance','Management','Marketing & Research']
const impactOptions=['Direct Compliance','Client Compliance','Operational','Advisory','Communication','Research','No Material Impact','Unclear']
const relevances=['Relevant','Irrelevant','Unclear']
let teamFilter='',urgencyFilter='',impactFilter='',relevanceFilter='',focusFilter=''
function assessment(x){
 const a=x.suggestion||{},v=x.assessment||{}
 const impacts=v.impacts||a.impacts||['Unclear']
 const relevance=v.relevance||a.relevance||'Unclear'
 const urgency=v.urgency||x.calendar?.urgency||a.urgency||'Unclear'
 const missing=a.decision==='pending_source'||(x.reg==='IA'&&!x.body&&!x.size)
 const routes=new Set(a.routes||[])
 if(missing){routes.clear();routes.add('Compliance')}
 else if(relevance==='Irrelevant')routes.clear()
 else{
  if(x.level==='High'||urgency==='High')routes.add('Compliance')
  if(x.level==='High')routes.add('Management')
  if(impacts.some(t=>['Client Compliance','Communication','Advisory'].includes(t)))routes.add('Consultants')
  if(impacts.includes('Research'))routes.add('Marketing & Research')
 }
 return {urgency,relevance,impacts,routes:[...routes],missing}
}
function focusMatch(x,k){
 const v=assessment(x),a=x.suggestion
 if(k==='Research only')return !v.missing&&v.impacts.length===1&&v.impacts[0]==='Research'
 if(k==='Research value')return a?.brief?.actions.some(t=>t.owner==='Marketing & Research')||['Medium','High'].includes(a?.research)||v.impacts.includes('Research')
 if(k==='Communication')return v.impacts.includes('Communication')
 if(k==='IA original needed')return v.missing&&x.reg==='IA'
 if(k==='Pending source')return v.missing
 if(k==='AI archive')return a?.decision==='archive'
 if(k==='AI include')return a?.decision==='include'
 if(k==='Needs review')return a?.decision==='needs_review'
 if(k==='Compliance review')return x.status==='Pending'&&a?.brief?.review_required&&a.decision!=='pending_source'
 if(k==='Rating conflicts')return a?.brief?(a.decision==='needs_review'||['High','Medium'].includes(a.level))!==['High','Medium'].includes(x.level)&&!v.missing&&x.status==='Pending':a?.level&&a.level!==x.level&&!v.missing&&!['Approved','Dismissed'].includes(x.status)
 if(k==='Priority review')return !v.missing&&!['Approved','Dismissed'].includes(x.status)&&(a?.decision==='needs_review'||x.status==='Escalated'||x.level!=='Low'||['High','Medium'].includes(a?.level)||v.urgency==='High')
 if(k==='Urgent review')return !v.missing&&!['Approved','Dismissed'].includes(x.status)&&(v.urgency==='High'||x.level==='High'||a?.level==='High'||dateWarning(x))
 return true
}
function dateWarning(x){
 const a=x.suggestion
 if(a?.brief)return ''
 if(x.calendar)return x.calendar.urgency==='High'?x.calendar.note:''
 if(!a||a.basis!=='Body')return ''
 for(const [type,value] of [['Response',a.deadline],['Event',a.event]]){
  if(!/^(\d{1,2} [A-Za-z]{3,9} \d{4}|\d{4}-\d{2}-\d{2})$/.test(value))continue
  const delta=(Date.parse(value+' 00:00:00 UTC')-Date.parse(today()+'T00:00:00Z'))/86400000
  if(delta>=0&&delta<=7)return type+' within 7 days · verify timing'
 }
 return ''
}
function businessFilters(){
 return '<div class="filters lens">'+select('focusFilter',['AI include','AI archive','Needs review','Pending source','Compliance review','Urgent review','Rating conflicts','IA original needed','Priority review','Research value','Research only','Communication'],focusFilter,'Review focus')+select('teamFilter',businessTeams,teamFilter,'Team')+select('impactFilter',impactOptions,impactFilter,'Impact type')+select('urgencyFilter',[...levels,'Unclear'],urgencyFilter,'Urgency')+select('relevanceFilter',relevances,relevanceFilter,'Relevance')+'</div>'
}
function fixedBrief(a){
 const b=a.brief
 const part=(title,content)=>content?'<h3>'+title+'</h3><p>'+esc(content)+'</p>':''
 const rows=(items,format)=>items.map(item=>'<p>'+esc(format(item))+'</p>').join('')
 return '<section class="business"><div class="caps">GUM v1.0 · '+(a.sample?'Saved · ':'')+esc(b.decision.replaceAll('_',' '))+' · '+esc(a.as_of)+'</div>'+
 '<p class="callout">'+esc(a.routing)+'</p>'+
 (b.review_required?'<p class="verify">'+esc(b.review_note||'Human review required.')+'</p>':'')+
 part('English brief',b.summary)+part('Affected parties',b.affected_parties.join(' / '))+
 part('Business lines',b.business_lines.join(' / '))+part('Implication for GUM',b.business_implication)+
 part('Assessment',[b.status,b.impact,b.timing].filter(Boolean).join(' · '))+part('Reason',b.reason)+
 rows(b.obligations,o=>o.party+' · '+o.requirement+' ['+o.evidence_id+']')+
 rows(b.dates,d=>d.type.replaceAll('_',' ')+' · '+(d.date||'See original wording')+' ['+d.evidence_id+']')+
 rows(b.actions,t=>t.owner+' · '+t.recommendation)+
 b.evidence.map(e=>'<blockquote><b>'+esc(e.id)+' '+esc(e.locator||'')+'</b><p>'+esc(e.quote)+'</p><small>'+esc(e.source_url)+'</small></blockquote>').join('')+'</section>'
}
function businessPanel(x){
 if(x.suggestion?.brief)return fixedBrief(x.suggestion)
 const a=x.suggestion,v=assessment(x)
 const notice=v.missing?'<div class="callout verify"><b>IA · title and link only</b><p>Open the original before assessing duties. A provisional Low rating does not clear the notice.</p></div>':''
 if(!a?.teams)return notice+'<p class="muted">Detailed AI assessment unavailable. Check the original before deciding.</p>'
 const note=x.calendar?.note||dateWarning(x)
 const researchOnly=focusMatch(x,'Research only')?'<p class="dateflag">Research use only. Confirm a specific GUM report or benchmark before retaining this item.</p>':''
 return notice+researchOnly+'<section class="business"><div class="caps">'+(a.sample||a.prompt_id!==s.briefVersion?'Historical AI assessment':'AI assessment')+' · '+esc(a.as_of)+' · '+esc(a.kind)+'</div>'+
 '<h3>Who is affected?</h3><p>'+esc(a.applicable)+'</p><h3>Source requirement or change</h3><p>'+esc(a.requirement)+'</p>'+
 '<div class="ratings">'+[['AI impact',a.level],['Urgency',v.urgency],['Research value',a.research],['Relevance',a.relevance]].map(([t,val])=>'<div><small>'+t+'</small><b>'+esc(val)+'</b></div>').join('')+'</div>'+
 '<div class="types">'+a.impacts.map(t=>'<span>'+esc(t)+'</span>').join('')+'</div><p>'+esc(note?'Model urgency · '+a.urgency+' (see calendar check below)':a.timing)+'</p>'+(note?'<p class="dateflag">'+note+'</p>':'')+
 '<h3>Suggested internal actions</h3>'+businessTeams.map(t=>'<div class="teamrow"><b>'+esc(t)+'</b><span>'+esc(a.teams[t]==='None'?'No specific action proposed.':a.teams[t])+'</span></div>').join('')+
 '<p class="muted">Review routing · '+esc(v.routes.join(' / ')||'No team assigned')+' · No automatic distribution</p></section>'
}
function assessmentEditor(x){
 const v=assessment(x)
 return '<div class="fields"><label>Urgency'+select('editUrgency',[...levels,'Unclear'],v.urgency)+'</label><label>Relevance'+select('editRelevance',relevances,v.relevance)+'</label></div><fieldset class="types"><legend>Impact types · select all that apply</legend>'+impactOptions.map(t=>'<label><input type="checkbox" name="effect" value="'+esc(t)+'" '+(v.impacts.includes(t)?'checked':'')+'>'+esc(t)+'</label>').join('')+'</fieldset>'
}
function reviewAssessment(){
 const impacts=Array.from(panel.querySelectorAll('[name=effect]:checked'),el=>el.value)
 if(!impacts.length)throw Error('Select at least one impact type.')
 if($('editRelevance').value==='Irrelevant'&&($('editLevel').value!=='Low'||!impacts.includes('No Material Impact')))throw Error('Irrelevant requires Low and No Material Impact.')
 return {impacts,urgency:$('editUrgency').value,relevance:$('editRelevance').value}
}
function feed(){
 root.innerHTML=heading('Regulatory Updates','Open a notice to verify the evidence, edit the assessment and confirm a decision.',btn('v2',icon(2)+' Alert Digest'))+
 '<div class="flex space"><small>Newest first · '+s.rows.length+' notices</small>'+btn('checks','Show scope checks','link')+'</div>'+'<div class="box"><div class="filters"><input id="search" placeholder="Search titles or analysis…" aria-label="Search" value="'+esc(q)+'">'+select('reg',regs,reg,'Regulator')+select('level',levels,level,'Impact')+select('status',[...states,'Scope check'],status,'Review status')+select('line',lines,line,'Business line')+btn('more',from||to?'Dates active':'More filters','link')+btn('reset','Clear','link')+'</div>'+businessFilters()+'<div id="more" class="filters" '+(from||to?'':'hidden')+'><small>Published</small><input type="date" aria-label="From" id="from" value="'+from+'"> – <input type="date" aria-label="To" id="to" value="'+to+'">'+btn('batch','Analyse pending')+btn('csv','Export CSV')+'</div><div id="table"></div></div>'
 $('search').oninput=e=>{q=e.target.value;page=0;table()}
 table()
}
function filtered(){
 return s.rows.filter(x=>focusMatch(x,focusFilter)&&(!teamFilter||assessment(x).routes.includes(teamFilter))&&(!impactFilter||assessment(x).impacts.includes(impactFilter))&&(!urgencyFilter||assessment(x).urgency===urgencyFilter)&&(!relevanceFilter||assessment(x).relevance===relevanceFilter)&&(!from||x.day>=from)&&(!to||x.day<=to)&&(!reg||x.reg==reg)&&(!level||x.level==level)&&(!status||x.status==status||(status=='Scope check'&&x.status=='Pending'&&((rehearsal?x.reg=='IA':!x.size)||x.reg=='SFC')))&&(!line||x.line==line)&&[x.title,x.summary,x.action,x.topic,x.url,x.owner,x.suggestion?.brief?.summary,x.suggestion?.brief?.affected_parties,x.suggestion?.brief?.business_implication,x.suggestion?.applicable,x.suggestion?.requirement,x.suggestion?.reason,x.suggestion?.kind,concise(x)].join(' ').toLowerCase().includes(q.toLowerCase()))
}
function table(latest=false){
 let a=(latest?[...s.rows]:filtered()).sort((a,b)=>b.day.localeCompare(a.day)),start=latest?0:page*10
 $('table').innerHTML='<div class="scroll"><table class="updates"><thead><tr><th>Date</th><th>Source</th><th>Title</th><th>Business</th><th>Impact</th><th>Status</th></tr></thead><tbody>'+a.slice(start,start+(latest?4:10)).map(x=>'<tr tabindex="0" data-id="'+x.id+'"><td class="date" title="'+x.day+'">'+shortDay(x.day)+'<br>'+x.day.slice(0,4)+'</td><td>'+tag(x.reg)+'</td><td><div class="title" title="'+esc(x.title)+'">'+esc(x.title)+'</div><small>'+esc(x.owner)+(x.suggestion?.brief?' · AI '+esc(x.suggestion.decision.replaceAll('_',' '))+' '+esc(x.suggestion.level||''):x.suggestion?.level?' · AI '+esc(x.suggestion.level):'')+(assessment(x).missing?' · Verify original':x.basis==='Title'?' · Title only':'')+(dateWarning(x)?' · '+dateWarning(x):'')+'</small></td><td>'+esc(x.line)+'</td><td>'+chip(x.level)+(latest?'':'<small class="urgency">Urgency · '+esc(assessment(x).urgency)+'</small>')+'</td><td><span class="state '+x.status+'">'+esc(x.status)+'</span></td></tr>').join('')+'</tbody></table></div>'+(a.length?'':'<div class="empty">No notices match these filters. '+btn('reset','Show all','link')+'</div>')+(latest?'':'<footer><span>'+(a.length?start+1:0)+'–'+Math.min(a.length,start+10)+' of '+a.length+'</span>'+btn('prev','Previous','',!page)+btn('next','Next','',start+10>=a.length)+'</footer>')
}
function events(a){return a.map(e=>'<p><small>'+esc(e.ts.slice(0,19).replace('T',' '))+'</small> &nbsp; '+esc(e.msg)+'</p>').join('')||'<p>No decisions yet.</p>'}
async function openItem(id){
 let d=await api('notice/'+id),x=current=d.item
 document.body.appendChild($('toast'))
 panel.innerHTML='<header>'+tag(x.reg)+chip(x.level)+'<small style="margin-right:auto">'+x.day+' · '+esc(x.source)+'</small>'+link(x)+btn('close','✕')+'</header><div class="pad"><div class="caps">'+esc(x.owner)+(x.owner.includes(x.line)?'':' &nbsp; / &nbsp; '+esc(x.line))+'</div><h2>'+concise(x)+'</h2>'+timeline(x)+businessPanel(x)+(x.suggestion?.decision==='pending_source'&&!x.summary?'':'<h3>Current review draft</h3><p>'+esc(x.summary)+'</p><h3 class="impact-heading">Impact on GUM</h3><p>'+esc(x.suggestion?.brief?x.action:x.suggestion?.reason||x.action)+'</p><small>'+(!x.suggestion?.brief&&x.suggestion?.reason?'AI assessment · verify before use':'Current assessment')+'</small><div class="takeaway"><strong>Recommended action</strong><p>'+esc(x.action)+'</p></div><blockquote><strong>Evidence · '+esc(x.basis)+'</strong><p>'+esc(x.quote)+'</p></blockquote>'+'<h3>Important dates</h3><p>Published · '+x.day+'<br>Event · '+esc(x.event||x.suggestion?.event||'Unverified')+'<br>Response deadline · '+esc(x.deadline||'Unverified')+'</p>'+comparison(x))+showSource(x)+'<small>'+esc(x.engine)+' · '+esc(x.topic)+'</small>'+
 (!rehearsal&&x.reg==='IA'?'<details><summary>Attach IA original</summary><p>Choose the original HTML or PDF saved from the official link.</p><input id="document" type="file" accept=".pdf,.html,.htm">'+btn('attach','Import text')+'</details>':'')+
 '<div class="flex space"><h2>Impact assessment</h2>'+(x.suggestion?.brief?.decision==='include'&&x.status==='Pending'?btn('adopt','Use AI draft'):'')+btn('analyse',s.config.provider==='local'?'Reanalyse':'Get AI suggestion','',x.status!='Pending'||assessment(x).missing)+'</div><small>'+(x.event&&x.url!==caseLink?'Event · '+esc(x.event)+'<br>':'')+'Response deadline · '+esc(x.deadline)+'</small><div class="fields"><label>Impact'+select('editLevel',x.level?levels:['Select impact',...levels],x.level)+'</label><label>Business line'+select('editLine',x.line?lines:['Select business',...lines],x.line)+'</label></div>'+
 assessmentEditor(x)+['summary','action','owner','note'].map((k,i)=>'<label>'+['English summary','Reason & next action','Suggested owner','Reviewer note'][i]+'<textarea id="'+k+'" rows="'+[3,3,1,2][i]+'">'+esc(x[k])+'</textarea></label>').join('')+((!x.body||x.reg=='SFC')?'<small>Before approval or dismissal, record which original you checked or why the entity is outside scope.</small>':'')+'<details><summary>Decision history</summary>'+events(d.events)+'</details></div><footer>'+select('decision',states,x.status)+btn('save','Save decision','primary')+'</footer>'
 if(!panel.open)panel.showModal()
 panel.scrollTop=0
}
const formats=['Daily Digest','Weekly Digest','High Impact Alerts','Date Range']
let format=3,asOf='',rangeStart=''
function period(){
 const end=asOf||today()
 const start=format===0?end:format===1?dayAt(end,-6):rangeStart||dayAt(end,-29)
 return {end,start,kind:formats[format]}
}
function digestRows(){
 const rows=[]
 for(const x of s.rows){
  const b=x.suggestion?.brief
  if(x.status==='Approved')rows.push(x)
  else if(x.status==='Pending'&&x.suggestion?.decision==='include'&&b){
   const actions=b.actions.map(a=>a.owner+' — '+a.recommendation)
   rows.push({...x,level:b.impact,line:b.business_lines.join(', '),summary:b.summary,
    owner:'AI analysis',action:[b.business_implication,...actions].filter(Boolean).join('\n'),
    event:b.dates.filter(d=>d.date).map(d=>d.type+' '+d.date).join(', '),deadline:'Unverified',assessment:null,status:'AI draft'})
  }
 }
 return rows.filter(x=>format!==2||x.level==='High')
}
function grouped(){
 const {start,end}=period(),m=new Map()
 for(const x of digestRows()){
  if(x.day<start||x.day>end)continue
  const k=JSON.stringify([x.day,x.title.toLowerCase().replace(/\s+/g,' '),x.level,x.line,x.summary,x.action,x.owner,x.status,x.assessment])
  if(!m.has(k))m.set(k,{...x,links:[]})
  m.get(k).links.push(x)
 }
 return [...m.values()].sort((a,b)=>levels.indexOf(a.level)-levels.indexOf(b.level)||b.day.localeCompare(a.day))
}
function subject(){
 const {start,end,kind}=period()
 return 'GUM | '+kind+' | '+(start===end?'':start+' to ')+end
}
function emailText(){
 const a=grouped()
 return ['Subject: '+subject(),'Dear colleagues,','Here are the latest regulatory updates for GUM. '+'Verify AI drafts against the original notices.',
 ...a.map((x,i)=>[(i+1)+'. ['+x.level+'] '+x.title,x.day+' | '+x.line+' | '+x.status,x.summary,...(x.assessment?['Urgency: '+x.assessment.urgency+' | Impact: '+x.assessment.impacts.join(', ')]:[]),'Next action: '+x.action,'Owner: '+x.owner,'Event: '+(x.event||'Unverified')+' | Response deadline: '+x.deadline,...x.links.map(y=>y.reg+' '+y.url)].join('\n')),
 'Coverage note: IA coverage is partial. Check original documents for scope and exceptions.','GUM Regulatory Monitor'].join('\n\n')
}
function digest(){
 const a=grouped(),{start,end}=period()
 const dates=digestRows().map(x=>x.day).sort(),latest=dates.at(-1)
 root.innerHTML=heading('Alert Digest','Select publication dates to share AI analysis directly.',rehearsal?'':btn('mail','Email digest','primary',!a.length))+
 '<div class="box pad"><div class="modes">'+[3,0,1,2].map(i=>btn('mode'+i,formats[i],i===format?'primary':'')).join('')+'</div>'+
 '<div class="flex digestPeriod" style="flex-wrap:wrap"><label>From <input type="date" id="rangeStart" value="'+start+'"></label><label>To <input type="date" id="asOf" value="'+end+'"></label>'+btn('today','Today','link')+(latest?btn('allDates','All dates','link')+btn('latest'+latest,'Latest issue · '+shortDay(latest),'link'):'')+'</div>'+
 '<div class="flex space"><h2>'+esc(subject())+'</h2><div class="flex">'+btn('copyDigest','Copy email','',!a.length)+btn('download','Download TXT','',!a.length)+'</div></div>'+
 '<p class="muted">'+a.length+' topics · '+a.filter(x=>x.level==='High').length+' High · '+'AI drafts and approved updates · both dates included'+'</p>'+
 (a.length?'<details><summary>Preview email</summary><pre class="mail-body">'+esc(emailText())+'</pre></details>':'<div class="empty">'+(start>end?'Start date must be on or before end date.':'No matching analysis. Try another date range.')+'</div>')+
 a.map(x=>'<div class="notice impact'+x.level+'">'+chip(x.level)+' &nbsp; '+esc(x.line)+' · '+x.day+' · '+x.status+(x.assessment?' · Urgency '+esc(x.assessment.urgency):'')+'<h3>'+esc(x.title)+'</h3>'+(x.links.length>1?'<small>Joint alert · '+x.links.length+' sources</small>':'')+'<p>'+esc(x.summary)+'</p><p><strong>'+esc(x.owner)+'</strong> · '+esc(x.action)+'</p><small>Response deadline · '+esc(x.deadline)+'</small><p>'+x.links.map(y=>tag(y.reg)+link(y)).join(' ')+btn('open'+x.id,'Review','link')+'</p></div>').join('')+'</div>'
}
async function mailPreview(){
 if(!s.briefVersion)throw Error('Open the updated platform via Start.cmd to preview this digest.')
 const recipient=sessionStorage.getItem('gumRecipient')||''
 const d=await api('mail/preview',{...period(),recipient})
 document.body.appendChild($('toast'))
 panel.innerHTML='<header><b>Email digest</b>'+btn('close','Close')+'</header><div class="pad">'+
 '<div class="caps">Internal distribution · '+(d.auto?'Automatic on approval':'Manual send')+'</div>'+
 '<h2>'+d.count+' notice(s) ready</h2>'+
 '<label>Recipient email<input id="mailTo" type="email" autocomplete="off" placeholder="reviewer@example.com" value="'+esc(recipient||d.recipient)+'"></label>'+btn('setRecipient','Save recipient & preview')+
 '<p class="muted">Saved for this browser tab only. Changing the recipient requires a new preview.</p>'+
 (d.ready?'<p>To <strong>'+esc(d.recipient)+'</strong></p>':'<p class="callout">'+(recipient?'SMTP is not configured.':'Enter your email and preview the digest.')+'</p>')+
 '<p class="muted">Includes unsent AI drafts and approved updates for this recipient. Reviewer notes stay private.</p>'+
 (d.count?'<b>'+esc(d.subject)+'</b><pre class="mail-body">'+esc(d.body)+'</pre>':'<p class="callout">No unsent results for this recipient and date range.</p>')+
 '<h3>Recent email batches</h3>'+ (d.history.map(h=>'<p>'+esc(h.stamp.slice(0,19).replace('T',' '))+' HKT · '+esc(h.state)+' · '+h.n+' notice(s)</p>').join('')||'<small>No email batches yet.</small>')+
 '<p class="muted">Accepted means the SMTP server accepted the message. Check unconfirmed sends with the mail provider before retrying.</p></div>'+
 '<footer>'+btn('mail','Refresh')+btn('sendMail','Send digest','primary',!d.ready||!d.count)+'</footer>'
 panel.dataset.token=d.token
 panel.dataset.recipient=d.recipient
 $('mailTo').oninput=()=>{panel.querySelector('[data-act=sendMail]').disabled=true}
 if(!panel.open)panel.showModal()
 panel.scrollTop=0
}
function sources(){
 root.innerHTML=heading('Source health',rehearsal?'The live run extracted 44 texts. This file includes all 67 index records and saved analysis excerpts.':'Latest collection attempts in Hong Kong time. Failed runs retain earlier records.')+'<div class="grid">'+regs.map(r=>{
 let a=s.rows.filter(x=>x.reg==r),n=a.filter(x=>rehearsal?x.basis=='Saved excerpt':x.size).length,last=s.runs.find(x=>x.reg===r)
 return '<section class="card">'+tag(r)+'<strong>'+n+' / '+a.length+'</strong><small>'+(rehearsal?'Saved excerpts':'Source texts')+' / records</small><div class="bar"><div style="width:'+100*n/(a.length||1)+'%"></div></div><p>'+esc(last?.status)+'</p></section>'}).join('')+
 '</div><div class="box pad"><h2>IA history & subscriptions</h2><p>Import a public press_releases.php JSON response. For protected articles use IA-Import.cmd on this computer or attach an official HTML / PDF from a notice. Email dates need confirmation.</p><p><input id="ia" type="file" accept=".json">'+btn('import','Import index')+'</p></div>'+
 '<div class="box scroll"><table><tr><th>Time</th><th>Source</th><th>Result</th><th>Rows</th></tr>'+s.runs.map(x=>'<tr><td>'+x.ts.slice(0,19).replace('T',' ')+'</td><td>'+x.reg+'</td><td>'+esc(x.status)+'</td><td>'+x.n+'</td></tr>').join('')+'</table></div>'
}
function settings(){
 if(rehearsal){root.innerHTML=heading('Analysis method','This offline replay uses saved outputs.')+'<div class="box pad"><h2>What the model does</h2><p>MiniLM retrieves relevant sentences and scores topics. Rules assign priority. The 67 historical summaries were curated with AI assistance. The replay includes historical model evidence excerpts and eight curated excerpts.</p><div class="callout">Launch Platform / Start.cmd to run inference, connect an optional language model or sync the official listings.</div></div>';return}
 let c=s.config
 root.innerHTML=heading('Model settings','Local analysis runs without an API key.')+'<div class="box pad settings"><h2>Analysis provider</h2><label>Provider'+select('provider',['local','openai','ollama'],c.provider)+'</label><div id="remote"><label>Base URL<input id="base" value="'+esc(c.base)+'"></label><div class="fields"><label>Model ID<input id="modelId" value="'+esc(c.model)+'"></label><label>Timeout in seconds<input id="timeout" type="number" value="'+Number(c.timeout)+'"></label></div><label>Credential variable'+select('keyEnv',['GUM_MODEL_KEY','OPENAI_API_KEY','DEEPSEEK_API_KEY'],c.keyEnv)+'</label><p class="muted">Set the selected variable in Platform/.env. Custom HTTPS hosts require ALLOWED_MODEL_HOST. Ollama uses a local server. Saved credential status: '+(s.hasKey?'available':'unset')+'.</p></div>'+
 '<div class="callout" id="explain"></div><div class="flex">'+btn('test','Test connection')+btn('config','Save settings','primary')+'</div><p id="result"></p></div><div class="box pad settings"><h2>Analysis prompt · v1.0</h2><p>Each request uses the same system message and a single public record, with its available annexes. Missing text or a known missing essential annex goes directly to manual review. API charges may apply to readable notices. No automatic client distribution.</p>'+btn('showPrompt','View fixed prompt')+'<pre class="mail-body" id="promptText" hidden></pre></div>'
 provider()
}
function provider(){
 const local=$('provider').value=='local'
 $('remote').hidden=local
 $('explain').textContent=local?'MiniLM ranks business themes and source sentences. Rules determine urgency. No public notice leaves the local model.':'Use an OpenAI-compatible Chat Completions endpoint or Ollama. A connection test sends a short synthetic prompt only.'
}
function v1Summary(main){
 const joined=main.map(r=>({r,x:s.rows.find(x=>x.url===r.url)})).filter(({x})=>x?.suggestion?.brief)
 if(!joined.length)return ''
 const rated=joined.filter(({x})=>x.suggestion.decision!=='pending_source')
 const count=k=>rated.filter(({x})=>x.suggestion.decision===k).length
 const flag=a=>a.decision==='needs_review'||['High','Medium'].includes(a.level)
 const errors=rated.filter(({r,x})=>(r.reference==='Review')!==flag(x.suggestion))
 const misses=errors.filter(({r})=>r.reference==='Review').length
 const previous=rated.filter(({r})=>(r.reference==='Review')===(benchmark.rows.find(z=>z.url===r.url)?.ai!=='Low')).length
 const unavailable=s.rows.filter(x=>x.suggestion?.decision==='pending_source').length
 return '<div class="box pad"><div class="flex space"><h2>Fixed prompt · v1.0</h2><small>'+rated.length+' / '+main.length+' reference items assessed</small></div>'+
 '<div class="ratings">'+[['Include',count('include')],['Archive',count('archive')],['Needs review',count('needs_review')],['Pending source · all',unavailable]].map(([k,n])=>'<div><small>'+k+'</small><b>'+n+'</b></div>').join('')+'</div>'+
 (rated.length?'<p><b>'+(rated.length-errors.length)+' / '+rated.length+' routing matches</b> · '+misses+' missed · '+(errors.length-misses)+' extra flags · previous prompt '+previous+' / '+rated.length+'</p><p class="muted">For comparison, High, Medium and needs_review enter the review queue. Low and archive do not. Pending sources are excluded. These are development labels, not independent human decisions.</p>'+
 '<details><summary>Inspect disagreements ('+errors.length+')</summary>'+errors.map(({x,r})=>'<p>'+btn('open'+x.id,esc(x.title),'link')+' · '+esc(x.suggestion.decision)+' '+esc(x.suggestion.level||'')+' · Reference '+esc(r.reference)+' · '+esc(r.reason)+'</p>').join('')+'</details>':'<p>Sync the original texts before analysis.</p>')+'</div>'
}
function replaySummary(main){
 const cohort=benchmark.rows
 const sample=main.map(r=>({...r,ai:cohort.find(x=>x.url===r.url)?.ai})).filter(x=>x.ai)
 const combined=sample.filter(x=>x.ai!=='Low'||cohort.find(y=>y.url===x.url).level!=='Low')
 const priorMatches=sample.filter(x=>(x.reference==='Review')===(cohort.find(y=>y.url===x.url).prior!=='Low')).length
 const disagreements=sample.filter(x=>(x.reference==='Review')!==(x.ai!=='Low'))
 const manual=s.rows.filter(x=>['Approved','Dismissed','Escalated'].includes(x.status)&&cohort.some(y=>y.url===x.url&&y.ai))
 const agree=manual.filter(x=>cohort.find(y=>y.url===x.url).ai===x.level)
 const nums=[['Collected',cohort.length,'Distinct URLs'],['Review needed',main.filter(x=>x.reference==='Review').length,'Reference · review'],['Archive',main.filter(x=>x.reference==='Archive').length,'Reference · archive'],['Unassessed',cohort.length-main.length,'IA titles · no reference']]
 function distribution(title,field,labels){
  return '<section class="box pad"><h2>'+title+'</h2>'+labels.map(label=>{
   const count=cohort.filter(x=>x[field]===label).length
   return '<div class="dist"><span>'+esc(label)+'</span><progress class="'+label.split(' ')[0]+'" max="'+cohort.length+'" value="'+count+'"></progress><b>'+count+'</b></div>'
  }).join('')+'</section>'
 }
 return '<div class="grid metrics">'+nums.map(([t,v,d])=>'<div class="card">'+t+'<strong>'+v+'</strong><small>'+d+'</small></div>').join('')+'</div>'+
 v1Summary(main)+'<div class="overview equal">'+distribution('Business lines · local','line',lines)+distribution('Impact ratings · local','level',levels)+'</div>'+
 '<div class="box pad"><div class="flex space"><h2>Historical model and reviewer comparison</h2>'+btn('v7','Time estimate · 31% saved →','link')+'</div>'+
 '<p><b>'+ (sample.length-disagreements.length)+' of '+sample.length+'</b> AI routing decisions matched the AI-assisted reference labels. High and Medium count as review. IA is excluded. Previous model run · '+priorMatches+' of '+sample.length+'.</p>'+
 '<p>'+(rehearsal?'Practice decisions · cleared on reset':'Saved reviewer decisions')+' · '+(manual.length?agree.length+' of '+manual.length+' matched the original AI rating.':'No decisions recorded yet.')+'</p>'+
 (manual.length?'<details><summary>Compare reviewer decisions</summary><div class="scroll"><table><tr><th>Notice</th><th>AI</th><th>Reviewer</th><th>Decision</th></tr>'+manual.map(x=>'<tr data-id="'+x.id+'" tabindex="0"><td>'+esc(x.title)+'</td><td>'+chip(cohort.find(y=>y.url===x.url).ai)+'</td><td>'+chip(x.level)+'</td><td>'+x.status+'</td></tr>').join('')+'</table></div></details>':'')+
 '<p>Priority review · '+combined.length+' items flagged by either screen, including '+combined.filter(x=>x.reference==='Review').length+' of '+main.filter(x=>x.reference==='Review').length+' reference positives. This includes the tuned local rules.</p>'+
 '<p>Business relevance · '+cohort.filter(x=>x.relevance==='Relevant').length+' potential uses, including research. '+cohort.filter(x=>x.research==='High').length+' high research value. Relevance alone does not require an alert.</p>'+
 '<p class="muted">DeepSeek · '+cohort.filter(x=>x.ai).length+' saved ratings · '+cohort.filter(x=>x.ai==='High').length+' High. The reference labels are development data, not independent human ground truth.</p>'+
 '<details><summary>AI disagreements ('+disagreements.length+')</summary>'+disagreements.map(x=>'<p>'+tag(x.reg)+' '+esc(x.title)+' '+chip(x.ai)+' · Reference '+esc(x.reference)+' · '+esc(x.reason)+' '+link(x)+'</p>').join('')+'</details>'+
 '<div class="callout"><strong>Estimated saving · 276.5 minutes over 13 weeks</strong><p>About 21 minutes per week for one reviewer, assuming two minutes per site check. This is a workload estimate, not measured staff time.</p></div></div><h2>Rule-based screening</h2>'
}
async function backtest(){
 const all=rehearsal?frozenDemo.replay:await (await fetch('static/replay.json')).json()
 if(view!=6)return
 const main=all.filter(x=>x.group=='Window'),extra=all.filter(x=>x.group=='Earlier')
 function score(rows,key,label){
 const n=k=>rows.filter(x=>x[key]===k).length,t=n('TP'),f=n('FP'),m=n('FN')
 return '<tr><td><strong>'+label+'</strong></td><td>'+rows.length+'</td><td>'+t+'</td><td>'+f+'</td><td>'+m+'</td><td>'+n('TN')+'</td><td>'+(100*t/(t+f)).toFixed(1)+'%</td><td>'+(100*t/(t+m)).toFixed(1)+'%</td></tr>'
 }
 root.innerHTML=heading('Backtest','18 Sep – 18 Dec 2026 · Three-month replay · Hong Kong time',rehearsal?'':'<a href="static/replay.csv" download>Download reference rows</a>')+replaySummary(main)+
 '<div class="box scroll"><table><tr><th>Sample</th><th>Items</th><th>Caught</th><th>False alerts</th><th>Missed</th><th>Archived correctly</th><th>Precision</th><th>Recall</th></tr>'+score(main,'before','Initial rules')+score(main,'result','Revised · same sample')+score(extra,'result','Earlier SFC · separate')+'</table></div>'+
 '<div class="callout">The revised rules still missed two of three review items in a separate set of 12 older SFC circulars. Check every SFC item for indirect exposure, including Low. The 44-row replay uses development data. IA is excluded because the archive is incomplete. These scores do not measure source coverage or summary accuracy.</div>'+
 '<h2>Errors to inspect</h2><p class="muted">Review means High or Medium. Compare the initial decision with the revised rating and open the original.</p><div class="box scroll"><table><tr><th>Sample</th><th>Notice and reference decision</th><th>Initial</th><th>Revised</th><th>Result</th></tr>'+all.filter(x=>x.before.startsWith('F')||x.result.startsWith('F')).map(x=>'<tr><td>'+tag(x.reg)+'<p>'+x.day+'</p></td><td>'+esc(x.title)+'<p><strong>'+x.reference+'</strong> · '+esc(x.reason)+'</p>'+link(x)+'</td><td>'+esc(x.baseline||'—')+'</td><td>'+chip(x.level)+'</td><td>'+(x.result=='FN'?'Missed':'Corrected')+'</td></tr>').join('')+'</table></div>'
}
function activity(){
 root.innerHTML=heading('Activity log','Latest review decisions and analysis attempts · HKT')+'<div class="box pad">'+(s.events.map(e=>'<p>'+btn('open'+e.id,esc(s.rows.find(x=>x.id==e.id)?.title.slice(0,64)),'link')+'</p>'+events([e])).join('<hr>')||'No changes yet. Review a notice to start the log.')+'</div>'
}
function saveFile(name,text){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\ufeff'+text],{type:'text/plain;charset=utf-8'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function reset(){teamFilter=impactFilter=urgencyFilter=relevanceFilter=focusFilter=level=line=reg=q=status=from=to='';page=0}
async function run(a){
 if(a==='showPrompt'){
 const prompt=await api('analysis-prompt')
 $('promptText').hidden=false
 $('promptText').textContent=['System · '+prompt.version,prompt.system,'User template',prompt.user].join('\n\n')
 return
 }
 if(a==='mail')return mailPreview()
 if(a==='setRecipient'){
 const input=$('mailTo')
 if(!input.value.trim()||!input.checkValidity())throw Error('Enter a valid email address.')
 sessionStorage.setItem('gumRecipient',input.value.trim())
 return mailPreview()
 }
 if(a==='sendMail'){
 if(!confirm('Send this digest to '+panel.dataset.recipient+'?'))return
 const result=await api('mail/send',{token:panel.dataset.token,recipient:panel.dataset.recipient,...period()})
 await mailPreview()
 toast('Email · '+result.delivery)
 return
 }
 if(a.startsWith('trial'))return trialAction(a)
 if(a==='basecase'){valuePage();return}
 if(a==='sync'&&rehearsal){if(!s.events.length||confirm('Clear practice decisions and reload the frozen sample?'))location.reload();return}
 if(a==='toDigest'){panel.close();view=2;format=0;asOf=current.day;draw();window.scrollTo(0,0);return}
 if(/^v\d/.test(a)){$('toast').style.display='none';view=+a[1];reset();draw();window.scrollTo(0,0);return}
 if(a.startsWith('open'))return openItem(a.slice(4))
 if(a.startsWith('lens')){reset();view=1;focusFilter=['AI include','AI archive','Needs review','Pending source','Priority review'][+a.slice(4)];draw();return}
 if(a.startsWith('day')){reset();view=1;from=to=a.slice(3);draw();return}
 if(a.startsWith('card')){reset();view=1;if(a==='card0')from=to=today();if(a==='card1')level='High';if(a==='card2')status='Pending';if(a==='card3'){from=dayAt(today(),-29);to=today()}draw();return}
 if(a.startsWith('mode')){rangeStart=period().start;format=Number(a.slice(4));digest();return}
 if(a==='allDates'){const dates=digestRows().map(x=>x.day).sort();rangeStart=dates[0];asOf=dates.at(-1);if(format!==2)format=3;digest();return}
 if(a==='today'||a.startsWith('latest')){rangeStart='';asOf=a==='today'?today():a.slice(6);digest();return}
 if(a==='copyDigest'){await navigator.clipboard.writeText(emailText());toast('Email copied');return}
 if(a=='next'||a=='prev'){page+=a=='next'?1:-1;table();return}
 if(a=='checks'){reset();status='Scope check';draw();return}
 if(a=='more'){$('more').hidden=!$('more').hidden;return}
 if(a=='reset'){reset();draw();return}
 if(a=='close'){panel.close();return}
 if(a=='sync'&&!s.briefVersion)throw Error('Open the updated service via Start.cmd before syncing.')
 if(a=='sync'){await api('sync',{});toast('Checking official lists and IA subscriptions…')}
 if(a==='adopt'){
  const b=current.suggestion.brief
  if(!confirm('Replace the editable draft with the AI proposal? Check it before saving.'))return
  $('summary').value=b.summary
  $('action').value=[b.business_implication,...b.actions.map(t=>t.owner+' — '+t.recommendation)].filter(Boolean).join('\n')
  if(b.actions.length)$('owner').value=[...new Set(b.actions.map(t=>t.owner))].join(', ')
  $('editLevel').value=b.impact
  const mapped=lines.find(l=>l.toLowerCase()===b.business_lines[0].toLowerCase())
  if(mapped)$('editLine').value=mapped
  $('editRelevance').value='Relevant'
  $('decision').value='Pending'
  toast('Draft copied. Check scope, dates and all business lines before saving.')
  return
 }
 if(a=='save'){
 if(!levels.includes($('editLevel').value)||!lines.includes($('editLine').value))throw Error('Check the original and choose a rating and business line.')
 if(!rehearsal&&!s.briefVersion)throw Error('Use Start.cmd to open the updated review service before saving.')
 let d={assessment:reviewAssessment(),version:current.version,status:$('decision').value,level:$('editLevel').value,line:$('editLine').value}
 for(let k of ['owner','note','summary','action'])d[k]=$(k).value
 const result=await api('review/'+current.id,d);panel.close();page=0;toast('Decision saved'+(result.delivery&&result.delivery!='Disabled'?' · Email '+result.delivery:''))
 }
 if(a=='import'||a=='attach'){
 let file=$(a=='import'?'ia':'document').files[0]
 if(!file)throw Error('Choose a source file first')
 if(a=='import')await api('ia',JSON.parse(await file.text()))
 else{
 let r=await fetch('api/document/'+current.id,{method:'POST',headers:{'X-GUM':'1'},body:file})
 if(!r.ok)throw Error((await r.json()).error)
 panel.close()
 }
 toast('Import complete')
 }
 if(a=='test'||a=='config'){
 let c={provider:$('provider').value,base:$('base').value,model:$('modelId').value,keyEnv:$('keyEnv').value,timeout:+$('timeout').value}
 await api('config/'+(a=='test'?'test':'save'),c)
 if(a=='test'){$('result').textContent='Connection verified';return}
 toast('Settings saved')
 }
 if(a=='batch'||a=='analyse'){
 if(!s.briefVersion)throw Error('Use Start.cmd to load the v1.0 prompt.')
 let items=(a=='batch'?filtered().filter(x=>x.status=='Pending'&&!assessment(x).missing).slice(0,100):[current]).map(({id,version})=>({id,version}))
 if(!items.length)throw Error('No pending items in the current filters')
 if(!confirm('Run analysis on '+items.length+' pending notice(s) using '+s.config.provider+'? Unsaved edits will be lost.'))return
 await api('analyze',{items});await load();if(a=='analyse')await openItem(current.id);return
 }
 if(a=='csv'){
 let cols=['kind','applicable','requirement','urgency','relevance','impacts','research','routes','ai_level','reg','day','title','url','line','level','owner','summary','action','status','basis','engine','note']
 saveFile('GUM-notices.csv',cols.join(',')+'\n'+filtered().map(x=>({...x.suggestion,...x,...assessment(x),ai_level:x.suggestion?.level})).map(x=>cols.map(k=>'"'+String(x[k]??'').replace(/^(?=\s*[=+@-])/,"'").replaceAll('"','""')+'"').join(',')).join('\n'));return
 }
 if(a==='download'){saveFile('GUM-'+formats[format].replaceAll(' ','-')+'-'+period().start+'-'+period().end+'.txt',emailText());return}
 await load()
}
document.addEventListener('click',async e=>{
 const el=e.target.closest('[data-act],[data-id]')
 if(!el)return
 try{el.disabled=true;await run(el.dataset.act||'open'+el.dataset.id)}
 catch(err){toast(err.message)}finally{el.disabled=false}
})
document.onkeydown=e=>{if(e.key=='Enter'&&e.target.dataset.id)e.target.click()}
document.onchange=e=>{
 let v=e.target.value
 if(e.target.name==='effect'){
  if(e.target.checked)for(const el of panel.querySelectorAll('[name=effect]'))if(el!==e.target&&(impactOptions.indexOf(el.value)>5||impactOptions.indexOf(v)>5))el.checked=false
  return
 }
 switch(e.target.id){
 case 'focusFilter':focusFilter=v;break
 case 'urgencyFilter':urgencyFilter=v;break
 case 'relevanceFilter':relevanceFilter=v;break
 case 'teamFilter':teamFilter=v;break
 case 'impactFilter':impactFilter=v;break
 case 'reg':reg=v;break
 case 'level':level=v;break
 case 'line':line=v;break
 case 'status':status=v;break
 case 'from':from=v;break
 case 'to':to=v;break
 case 'rangeStart':rangeStart=v;if(format!==2)format=3;digest();return
 case 'asOf':if(format>=2)rangeStart=period().start;asOf=v;digest();return
 case 'provider':$('base').value=v===s.config.provider?s.config.base:v=='ollama'?'http://127.0.0.1:11434':'https://api.openai.com/v1';provider();return
 default:return
 }
 page=0;table()
}
load().catch(e=>toast(e.message))

