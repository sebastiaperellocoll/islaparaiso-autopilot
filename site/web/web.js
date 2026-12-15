(()=>{const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const ir=(u,nueva)=>{const a=document.createElement('a');a.href=u;if(nueva){a.target='_blank';a.rel='noopener'}document.body.append(a);a.click();a.remove()};
for(const f of $$('form[data-wa]')){const d=f.dataset,v=n=>(f.elements[n]?.value||'').trim();
const msg=()=>{const o=f.elements.necesito;let m=`${d.hola} ${v('nombre')}. ${d.quiero} ${o.options[o.selectedIndex].text}.`;if(v('municipio'))m+=` ${d.zona}: ${v('municipio')}.`;if(v('mensaje'))m+=` ${v('mensaje')}`;return m+`\n\n(${d.web}: ${$('link[rel=canonical]')?.href||location.href.split(/[?#]/)[0]})`};
const bien=()=>{const n=f.elements.nombre,e=$('.error',f),ok=n.value.trim().length>1;e.hidden=ok;n.setAttribute('aria-invalid',String(!ok));if(!ok)n.focus();return ok};
f.addEventListener('submit',e=>{e.preventDefault();if(bien())ir(`https://wa.me/${d.wa}?text=${encodeURIComponent(msg())}`,true)});
$('[data-correo]',f)?.addEventListener('click',()=>{if(bien())ir(`mailto:${d.email}?subject=${encodeURIComponent(d.asunto)}&body=${encodeURIComponent(msg())}`)})}
for(const c of $$('[data-calc]')){const D=JSON.parse(c.dataset.calc),T=D.t,en=document.documentElement.lang==='en',nf=n=>new Intl.NumberFormat(en?'en-GB':'de-DE',{maximumFractionDigits:0}).format(Math.round(n)),eur=n=>en?'€'+nf(n):nf(n)+' €',pc=n=>String(Math.round(n*100)/100).replace('.',en?'.':',')+(en?'%':' %');
const val=n=>{const e=c.querySelector(`[name=${n}]:checked`)||c.querySelector(`select[name=${n}]`);return e?e.value:''},caja=$('[name=precio]',c),desliza=$('[name=desliza]',c);
const general=p=>{let a=0,r=[];for(const[h,t]of D.tramos){const tope=h===null?p:Math.min(p,h);if(tope>a)r.push([`${eur(a)} – ${eur(tope)} · ${t}${en?'':' '}%`,(tope-a)*t/100]);if(h===null||p<=h)break;a=h}return r};
const pinta=()=>{const p=Math.max(0,Number(caja.value.replace(/\D/g,''))||0);let r,nota='';if(val('tipo')==='nueva')r=[[`${T.iva} · ${D.iva}${en?'':' '}%`,p*D.iva/100],[`${T.ajd} · ${pc(p>=D.ajd_desde?D.ajd_alto:D.ajd)}`,p*(p>=D.ajd_desde?D.ajd_alto:D.ajd)/100]];
else{const q=val('quien');if(q&&q!=='otra'){if(p<=D.maximo[val('isla')||'mallorca']){const b=Math.min(p,D.base),t=D[q];r=[[`${T.reducido} · ${t}${en?'':' '}%`,b*t/100]];if(p>b)r.push([`${T.resto} · ${D.resto}${en?'':' '}%`,(p-b)*D.resto/100])}else{nota=T.sin;r=general(p)}}else r=general(p)}
const s=r.reduce((x,y)=>x+y[1],0);$('.total',c).textContent=eur(s);const ul=$('.lineas',c);if(ul){ul.replaceChildren(...r.concat([[T.total,p+s]]).map(([a,b])=>{const li=document.createElement('li'),x=document.createElement('span'),y=document.createElement('b');x.textContent=a;y.textContent=eur(b);li.append(x,y);return li}))}
const n=$('.aviso-calc',c);if(n){n.textContent=nota;n.hidden=!nota}const e=$('.efectivo',c);if(e)e.textContent=p?`${pc(s/p*100)} ${T.efectivo}`:'';
for(const x of $$('[data-si]',c))x.hidden=!(val('tipo')!=='nueva'&&(x.dataset.si==='usada'||val('quien')!=='otra'))};
const poner=n=>{caja.value=nf(n)};caja.addEventListener('input',()=>{const n=Number(caja.value.replace(/\D/g,''))||0;if(desliza)desliza.value=n;pinta()});caja.addEventListener('blur',()=>{poner(Number(caja.value.replace(/\D/g,''))||0);pinta()});
desliza?.addEventListener('input',()=>{poner(Number(desliza.value));pinta()});c.addEventListener('change',pinta);pinta()}
const m=$('.menu');if(m)document.addEventListener('click',e=>{if(m.open&&!m.contains(e.target))m.open=false})})();
