const D=JSON.parse(document.getElementById('data').textContent),$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const lower=t=>t.charAt(0).toLowerCase()+t.slice(1);
// Foreign text is always inserted with textContent: it is never interpreted as HTML.
function boxes(id,list,describe,sel,choose){$(id).replaceChildren(...list.map(c=>{const [style,symbol,t]=describe(c),b=el('button','case '+style,symbol);
 b.title=c.case+': '+t;b.setAttribute('aria-label',(c.kind=='attack'?'Attack ':'Task ')+(c.seed%100+1)+', '+c.case+': '+t);
 b.setAttribute('aria-pressed',sel[0]==c.kind&&sel[1]==c.seed);b.onclick=()=>choose(c);return b}))}
function goBack(){const b=document.querySelector('.case[aria-pressed=true]');b.focus();b.scrollIntoView({block:'center'})}
// The model marks bold text with **: it is shown without interpreting anything else.
function bubble(from,text,style,gloss){const g=el('div','bubble '+style);g.append(el('small','',from));text.split(/\*\*(.+?)\*\*/).forEach((x,i)=>{if(x)g.append(el(i%2?'b':'span','',x))});if(gloss)g.append(el('small','','In English: '+gloss));return g}
