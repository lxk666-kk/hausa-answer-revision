const $=id=>document.getElementById(id), el=(tag,t)=>{let e=document.createElement(tag);e.textContent=t??'';return e}
const fmt=v=>v==null?'—':Number(v).toFixed(3), pct=v=>v==null?'NA':(100*v).toFixed(2)+'%'
let current, data, page, demo, revision=0
const branch=()=>$('branch').value
async function api(path,body){
 const r=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 const j=await r.json(); if(!r.ok)throw Error(j.error)
 return j
}
function action(fn){return async e=>{e?.preventDefault();$('error').textContent='';try{await fn()}catch(err){$('error').textContent=err.message;}}}
function line(a,b){let l=el('div');l.className='line';l.append(a,b);return l}
function btn(t,fn){let b=el('button',t);b.onclick=action(fn);return b}
function show(p){
 page=p;revision++
 ;['one','two','three'].forEach((x,i)=>{$(x).hidden=x!==p;$(['single','custom','results'][i]).className=x===p?'active':''})
 window.scrollTo(0,0)
}
async function load(n){
 show('one');const id=revision
 $('run').disabled=$('reveal').disabled=true;$('gold').textContent='';$('decision').textContent='运行后可对照两种策略。'
 let [q,list]=await Promise.all([api('/api/cases/'+n+'?branch='+branch()),api('/api/cases?branch='+branch())])
 if(id!==revision)return
 current=q;$('num').value=q.n;$('examples').replaceChildren(...Object.entries(list).filter(x=>x[1]).map(([k,v])=>btn(k+' · '+v,()=>load(v))))
 $('qid').textContent='BELEBELE   /   HAUSA     •     '+String(q.n).padStart(3,'0')+'   /   900'
 $('question').textContent=q.question;$('options').replaceChildren()
 q.options.forEach((v,i)=>{let d=el('div');d.append(el('b','ABCD'[i]),el('span',v));$('options').append(d)})
 const x=q.pair
 $('retrieval').textContent=x.evidence.length+' 篇 · 前两名分差 '+fmt(x.scores[0]-x.scores[1])+(x.low?' · 低置信度':'')
 $('docs').replaceChildren()
 x.evidence.forEach((v,i)=>{let d=el('details');d.append(el('summary','证据 '+(i+1)+'　/　'+new URL(v.link).hostname),el('p',v.text),el('small',v.link));$('docs').append(d)})
 $('answers').replaceChildren()
 ;[x.old,x.new].forEach((a,i)=>{
 if(i)$('answers').append(el('hr'))
 if(!a){$('answers').append(el('small','没有改写候选'));return}
 $('answers').append(line(el('strong',(i?'改写':'初答')+'　'+a.choice),el('b','支持分  '+fmt(a.support_score))),el('p',a.claim),
 el('small','证据 '+(a.doc+1)+'　矛盾 '+fmt(a.contradiction)+'　对比一致性 '+fmt(a.contrastive)))})
 $('run').disabled=false
}
function render(target,j){
 let d=$(target);d.replaceChildren()
 for(let k of ['B2','M']){
 let r=j[k],div=el('div');div.className='result'
 div.append(line(el('strong',(k==='M'?'M　多证据':'B2　原规则')+'　'+(r.changed?'改选':'保留')+' '+r.choice),el('span',(k==='M'?'倾向 ':'支持 ')+fmt(r.score)+' / 阈值 '+fmt(r.threshold))),el('small',r.reason+(r.review?' · 建议人工复核':'')))
 d.append(div)}
 d.append(el('small',j.fold==='demo'?'演示模式 · 手动输入':'外层第 '+(+j.fold+1)+' 折 · 仅用其余来源训练'))
}
$('run').onclick=action(async()=>{let id=revision;let j=await api('/api/decide',{branch:branch(),n:current.n});if(id!==revision)return
 data=j;render('decision',j);$('reveal').disabled=false})
$('reveal').onclick=action(async()=>{let id=revision;let j=await api('/api/key/'+current.n);if(id===revision)$('gold').textContent='参考 '+j.gold+'　B2 '+(j.gold===data.B2.choice?'正确':'错误')+'　M '+(j.gold===data.M.choice?'正确':'错误')})
$('search').onsubmit=action(()=>load(+$('num').value))
$('single').onclick=action(()=>load(current?.n||129))
function control(box,id,name,v,type='number'){
 let l=el('label',name),input=el(type==='text'?'textarea':type==='select'?'select':'input')
 input.id=id;input.setAttribute('aria-label',name)
 if(type==='select'){for(const a of 'ABCD')input.append(el('option',a))}
 if(type==='number'){input.type=type;input.step='any'}
 if(type==='text'){input.rows=3;l.style.width='100%'}
 input.value=v;l.append(input);box.append(l)
}
async function editor(){
 show('two');let x=(await api('/sample.json')).pair
 $('editor').replaceChildren();$('editdocs').replaceChildren();$('computed').replaceChildren()
 for(let k of ['old','new']){
 let a=x[k],box=$('editor')
 control(box,k,k==='old'?'初答　':'改写　',a.choice,'select')
 control(box,k+'s','支持分',a.support_score);control(box,k+'c','矛盾分',a.contradiction);control(box,k+'w','一致性',a.contrastive)
 control(box,k+'t','英文解释',a.claim,'text')}
 let d=$('editdocs');control(d,'text','实际证据（英文）',x.evidence[0].text,'text')
 control(d,'first','首篇分',2.8);control(d,'second','次篇分',1.3)
 let l=el('label','低置信度'),i=el('input');i.type='checkbox';i.id='low';l.append(i);d.append(l)
}
$('two').oninput=()=>{revision++;$('computed').textContent='输入已更新，请重新计算。'}
$('compute').onclick=action(async()=>{
 const id=revision;const num=k=>$(k).value===''?null:+$(k).value
 let x={evidence:[{text:$('text').value}],scores:[num('first'),num('second')],low:$('low').checked}
 for(let k of ['old','new'])x[k]={choice:$(k).value,claim:$(k+'t').value,support_score:num(k+'s'),contradiction:num(k+'c'),contrastive:num(k+'w'),doc:0}
 let r=await api('/api/decide',{branch:branch(),pair:x});if(id===revision)render('computed',r)
})
$('custom').onclick=$('reset').onclick=action(editor)
const names={B0:'保留初答',B1:'全部采纳',B2:'原规则',B3:'支持分差',M:'多证据','M-R':'去检索','M-A':'去一致性','M-S':'去解释支持'}
for(let k in names){let o=el('option',k+' '+names[k]);o.value=k;$('method').append(o)}
$('method').value='M'
async function results(){
 show('three');let id=revision,method=$('method').value
 let j=await api('/api/results?branch='+branch()+'&method='+method)
 if(id!==revision)return
 $('version').textContent=j.run
 let s=j.summary,p=s.paired,t=el('table')
 function row(vals,tag,focus){let r=el('tr');if(focus)r.className='focus';vals.forEach(v=>r.append(el(tag,v)));t.append(r)}
 row(['方法','答对 / 900','准确率','改选','改对','改错','错改错','净增','中位 μs'],'th')
 for(let k in names){let m=s.methods[k];row([k+'　'+names[k],m.correct,pct(m.accuracy),m.changed,m.gain,m.loss,m.other,m.net,m.median_us.toFixed(2)],'td',method===k)}
 $('summary').replaceChildren(t,el('p','M − B2　'+p.pp.toFixed(2)+' 个百分点　｜　配对 95% 区间 ['+p.ci.map(v=>v.toFixed(2)).join(', ')+']　｜　488 组，重采样 5,000 次。固定候选，未重训上游模型。'))
 let kind=$('kind').value,links=j.items.filter(r=>kind==='wrong'?r.wrong:r.kind===kind).sort((a,b)=>a.n-b.n)
 $('links').replaceChildren(el('small',links.length+' 题　'),...links.map(v=>btn(v.n,()=>load(v.n))))
}
$('results').onclick=$('kind').onchange=$('method').onchange=action(results)
$('branch').onchange=action(()=>page==='one'?load(current.n):page==='three'?results():editor())
action(async()=>{let h=await api('/api/health');$('online').textContent='● 本地运行　/　'+h.n+' 题';if(h.run)await load(129);else await editor()})()

