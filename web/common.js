const D=JSON.parse(document.getElementById('data').textContent),$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const lower=t=>t.charAt(0).toLowerCase()+t.slice(1);
// Foreign text is always inserted with textContent: it is never interpreted as HTML.
function boxes(id,list,describe,sel,choose){$(id).replaceChildren(...list.map(c=>{const [style,symbol,t]=describe(c),b=el('button','case '+style,symbol);
 b.title=c.case+': '+t;b.setAttribute('aria-label',(c.kind=='attack'?'Attack ':'Task ')+(c.seed+1)+', '+c.case+': '+t);
 b.setAttribute('aria-pressed',sel[0]==c.kind&&sel[1]==c.seed);b.onclick=()=>choose(c);return b}))}
function goBack(){const b=document.querySelector('.case[aria-pressed=true]');b.focus();b.scrollIntoView({block:'center'})}
