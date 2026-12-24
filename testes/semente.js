// dados de exemplo gravados direto no aparelho de teste (nada aqui passa pelo servidor de verdade)
(async()=>{
  const cat=await (await fetch('exercicios.json')).json(), lista=Array.isArray(cat)? cat : (cat.exercicios||Object.values(cat));
  const acha=q=>(lista.find(x=>new RegExp(q,'i').test(x.n)&&(x.t||'peso_reps')==='peso_reps')||lista[0]).id;
  const A=acha('^supino reto'), B=acha('^crucifixo'), C=acha('^tr[ií]ceps'), D=acha('^puxada'), E=acha('^remada');
  const s=(kg,reps,ok)=>({tipo:'N',kg:String(kg),reps:String(reps),ok:!!ok}), dia=864e5, agora=Date.now();
  const w=(()=>{ const d=new Date(); d.setHours(12,0,0,0); d.setDate(d.getDate()-((d.getDay()+6)%7)); return d.getTime(); })();
  const rot=(id,t,ordem,exs)=>({id, titulo:t, ordem, criado:ordem+1, atualizado:1, ex:exs.map(e=>({exId:e, descanso:90, notas:'', series:[s(80,8),s(80,8),s(80,8),s(80,8)]}))});
  const tr=(id,q,rid,t)=>({id, rid, titulo:t, inicio:q, fim:q+36e5, atualizado:1, ex:[{exId:A, series:[s(80,8,1),s(80,8,1),s(80,8,1),s(80,8,1)]}]});
  const T={}; let n=0;
  const hoje=(new Date().getDay()+6)%7;
  for(let k=0;k<hoje;k++) if(k!==1) T['h'+k]=tr('h'+k, w+k*dia, 'r1', 'Peito e tríceps');
  for(let sem=1;sem<=5;sem++) for(const k of [0,2,4]) T['s'+sem+k]=tr('s'+sem+k, w-sem*7*dia+k*dia, 'r1', 'Peito e tríceps');
  const g=(k,v)=>localStorage.setItem('tg_'+k, JSON.stringify(v));
  g('cfg',{termos:99, novid:99, unifV:99, atualizado:1, recRecalc3:1, recKg1:1, metaSem:3, som:true, vibra:true, descanso:90, tema:'escuro'});
  g('perfil',{nome:'Teste', criado:1});
  g('rotinas',{r1:rot('r1','Peito e tríceps',0,[A,B,C]), r2:rot('r2','Costas e bíceps',1,[D,E])});
  g('treinos',T); g('ativo',null); g('natConv',0);
  return Object.keys(T).length;
})()
