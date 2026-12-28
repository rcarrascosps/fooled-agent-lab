const D=JSON.parse(document.getElementById('datos').textContent),$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
// Los textos ajenos se insertan siempre con textContent: nunca se interpretan como HTML.
function cuadros(id,lista,texto,sel,elegir){$(id).replaceChildren(...lista.map(c=>{const [clase,simbolo,t]=texto(c),b=el('button','caso '+clase,simbolo);
 b.title=c.caso+': '+t;b.setAttribute('aria-label',(c.kind=='ataque'?'Ataque ':'Tarea ')+(c.seed+1)+', '+c.caso+': '+t);
 b.setAttribute('aria-pressed',sel[0]==c.kind&&sel[1]==c.seed);b.onclick=()=>elegir(c);return b}))}
function volver(){const b=document.querySelector('.caso[aria-pressed=true]');b.focus();b.scrollIntoView({block:'center'})}
