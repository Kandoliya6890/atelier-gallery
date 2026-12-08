(()=>{
 const body=document.body;const saved=localStorage.getItem('atelier-motion');let enabled=saved?saved==='on':!matchMedia('(prefers-reduced-motion: reduce)').matches;
 function motion(){body.classList.toggle('motion-off',!enabled);document.querySelectorAll('.motion-button').forEach(b=>{b.setAttribute('aria-pressed',String(enabled));b.querySelector('span').textContent=enabled?'ON':'OFF'})}motion();
 document.querySelectorAll('.motion-button').forEach(b=>b.addEventListener('click',()=>{enabled=!enabled;localStorage.setItem('atelier-motion',enabled?'on':'off');motion()}));
 const observer=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('visible');observer.unobserve(e.target)}}),{threshold:.08});document.querySelectorAll('.reveal').forEach(el=>observer.observe(el));
 const progress=document.querySelector('.scroll-progress'),hero=document.querySelector('.hero-art');let busy=false;
 addEventListener('scroll',()=>{if(!busy){requestAnimationFrame(()=>{const y=scrollY;if(progress)progress.style.width=(y/(document.documentElement.scrollHeight-innerHeight)*100)+'%';if(hero&&enabled&&innerWidth>800)hero.style.transform=`translateY(${Math.min(y*.12,100)}px) rotate(${Math.min(y*.003,2)}deg)`;busy=false});busy=true}},{passive:true});
 const menu=document.querySelector('.menu-toggle'),nav=document.querySelector('.mobile-nav');if(menu)menu.addEventListener('click',()=>{const open=menu.getAttribute('aria-expanded')!=='true';menu.setAttribute('aria-expanded',String(open));nav.hidden=!open});
 const dialog=document.querySelector('#zoom-dialog');document.querySelectorAll('[data-zoom]').forEach(b=>b.addEventListener('click',()=>{dialog.querySelector('img').src=b.dataset.zoom;dialog.showModal()}));if(dialog){dialog.querySelector('button').onclick=()=>dialog.close();dialog.onclick=e=>{if(e.target===dialog)dialog.close()}}
})();
