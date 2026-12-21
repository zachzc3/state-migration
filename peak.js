/* When each county peaked: the census year it held its largest share of the U.S. population.
   peak.json (built by scripts/build_peak.py) on the county outlines index.html loads for the census map (H.paths). */
(function(){
  'use strict';
  let P=null,loading=false,zoom=null,cols=[],byF={};
  const pk={on:new Set(),f:localStorage.wacPkF||null,s:null,bk:localStorage.wacPkB!=='0'};
  // books, films and shows set where and when a place was near its height: [title, when, lat, lon, label lines, dx, dy, anchor]
  const BOOKS=[
    ['Beezus and Ramona','1950s',45.53,-122.65,['Beezus and','Ramona'],8,-20,'start'],
    ['Legends of the Fall','1910s',47.8,-112.2,['Legends','of the Fall'],8,4,'start'],
    ['Little Town on the Prairie','1880s',44.39,-97.55,['Little Town','on the Prairie'],0,-34,'middle'],
    ['them','1937–67',42.35,-83.1,['them'],8,-14,'start'],
    ['The Adventures of Tom Sawyer','1840s',39.71,-91.37,['The Adventures','of Tom Sawyer'],0,-34,'middle'],
    ['O Pioneers!','c. 1900',40.09,-98.52,['O Pioneers!'],0,-20,'middle'],
    ['Daughter of Fortune','1840s',38.58,-121.3,['Daughter','of Fortune'],8,-30,'start'],
    ['Kit Carson’s Autobiography','1840s–50s',36.41,-105.57,['Kit Carson’s','Autobiography'],6,-34,'start'],
    ['The O.C.','2000s',33.62,-117.9,['The O.C.'],6,-20,'start'],
    ['Breaking Bad','c. 2010',35.08,-106.65,['Breaking Bad'],0,16,'middle'],
    ['Killers of the Flower Moon','1920s',36.67,-96.33,['Killers of the','Flower Moon'],0,16,'middle'],
    ['October Sky','1950s',37.38,-81.65,['October Sky'],0,-20,'middle'],
    ['Little Bitty Lies','2000s',33.75,-84.39,['Little Bitty Lies'],0,-20,'middle'],
    ['Uncle Tom’s Cabin','c. 1850',29.97,-90.1,['Uncle Tom’s','Cabin'],0,-34,'middle'],
    ['Lonesome Dove','1870s',29.4,-100.9,['Lonesome Dove'],0,-20,'middle'],
    ['The Florida Project','2010s',28.3,-81.42,['The Florida','Project'],12,-24,'start'],
    ['Moby-Dick','1840s',41.28,-70.08,['Moby-Dick'],14,17,'end'],
    ['Rip Van Winkle','c. 1789',42.2,-74.1,['Rip Van','Winkle'],-6,-30,'middle'],
    ['Farmer Boy','1860s',44.85,-74.29,['Farmer Boy'],-6,-20,'end'],
    ['The Call of the Wild','1890s',59.46,-135.3,['The Call','of the Wild'],-2,-34,'middle'],
    ['North Shore','1980s',21.6,-158.1,['North Shore'],-8,14,'end']];
  const dark=()=>matchMedia('(prefers-color-scheme: dark)').matches;
  const palette=()=>{const a=dark()?['#7a66d6','#5f7fe0','#3f9bd8','#2bb0ae','#3dba7c','#74c04f','#b3bd35','#e6b422','#ee8a22','#e9602a','#e23b30']
      :['#2d1a66','#2f4aa3','#2272b2','#1f9aa3','#2fae7c','#62b94f','#a9bf35','#f0b51e','#ee8420','#e25a22','#d72a20'];
    const f=d3.interpolateRgbBasis(a);return P.y.map((y,i)=>f(i/(P.y.length-1)))};
  const share=(f,i)=>P.c[f][i]/P.us[i];
  const pShare=s=>{const v=100*s;return !v?'0%':v>=.01?v.toFixed(3)+'%':v.toPrecision(2)*1+'%'};
  const nm=f=>`${byF[f].name}${+f.slice(2)>=510&&!/City$/.test(byF[f].name)?' city':''}, ${sAb(f)}`;
  const yl=i=>P.y[i]===2025?'2025 (estimate)':P.y[i];
  const est=(f,i)=>(P.e[f]||0)>>i&1;
  function tipHtml(f){const [k,firm]=P.p[f],n=P.c[f][k],now=P.y.length-1;
    return `<b>${nm(f)}</b><br>${k===now?`At its peak now, with ${pShare(share(f,k))}`:`Peaked in <b>${P.y[k]}</b> with ${pShare(share(f,k))}`} of the U.S. population: ${est(f,k)?'about ':''}${fmt(n)} people.${k===now?'':`<br>Now: ${pShare(share(f,now))} (${fmt(P.c[f][now])})`}<br><span class="m">${firm?'Peak year is firm':'Peak year is a best estimate'}</span>`}

  function build(){
    $('pkLeg').onclick=e=>{const b=e.target.closest('button');if(!b)return;toggle(+b.dataset.i)};
    $('pkClr').onclick=()=>{pk.on.clear();paint()};
    $('pkBk').checked=pk.bk;$('pkBk').onchange=e=>{pk.bk=e.target.checked;localStorage.wacPkB=pk.bk?'1':'0';labels()};
    const groups=d3.group(H.paths.filter(p=>P.p[p.id]),p=>p.id.slice(0,2));
    $('pkSel').innerHTML=SFIPS.map((s,i)=>`<optgroup label="${F.states[i]}">${(groups.get(s)||[]).slice().sort((a,b)=>a.name.localeCompare(b.name)||a.id.localeCompare(b.id)).map(p=>`<option value="${p.id}">${nm(p.id)}</option>`).join('')}</optgroup>`).join('');
    $('pkSel').onchange=e=>pick(e.target.value);
    const svg=d3.select('#pkMap').attr('viewBox','0 0 960 580'),g=svg.append('g').attr('class','pkz');
    g.append('g').attr('class','pkc').selectAll('path').data(H.paths.filter(p=>P.p[p.id])).join('path').attr('d',p=>p.d).attr('vector-effect','non-scaling-stroke').style('cursor','pointer')
      .on('mousemove',(e,p)=>showTip(e,tipHtml(p.id))).on('mouseleave',hideTip).on('click',(e,p)=>pick(p.id));
    g.append('path').attr('class','pks').attr('d',H.smesh).attr('fill','none').attr('stroke-width',1.3).attr('vector-effect','non-scaling-stroke').style('pointer-events','none');
    g.append('path').attr('class','pkh').attr('fill','none').attr('stroke-width',2.2).attr('vector-effect','non-scaling-stroke').style('pointer-events','none');
    svg.append('g').attr('class','pkb');
    // the page keeps scrolling over the map: wheel zooms only with Ctrl, and one finger pans only once zoomed in
    zoom=d3.zoom().scaleExtent([1,12]).translateExtent([[0,0],[960,580]])
      .filter(e=>{const k=d3.zoomTransform(svg.node()).k;if(e.type==='wheel')return e.ctrlKey;if(e.touches)return k>1||e.touches.length>1;return !e.button&&(k>1||e.type==='dblclick')})
      .on('zoom',e=>{g.attr('transform',e.transform);place(e.transform);svg.style('touch-action',e.transform.k>1?'none':'pan-y');$('pkOut').disabled=e.transform.k<=1;$('pkIn').disabled=e.transform.k>=12;hideTip()});
    svg.call(zoom).style('touch-action','pan-y');
    $('pkIn').onclick=()=>svg.transition().duration(250).call(zoom.scaleBy,2);
    $('pkOut').onclick=()=>svg.transition().duration(250).call(zoom.scaleBy,.5);
    $('pkOut').disabled=true;
    $('pkTbl').onclick=e=>{const b=e.target.closest('button');if(b)toggle(+b.dataset.i)};
    let t=null,w0=innerWidth;addEventListener('resize',()=>{if(innerWidth===w0)return;w0=innerWidth;clearTimeout(t);t=setTimeout(()=>{labels();line()},150)});
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>{paint();labels();line()});
  }
  function toggle(i){pk.on.has(i)?pk.on.delete(i):pk.on.add(i);paint()}
  function pick(f){pk.f=f;localStorage.wacPkF=f;outline();line()}
  function outline(){d3.select('#pkMap .pkh').attr('d',byF[pk.f].d).attr('stroke',css('--ink'));$('pkSel').value=pk.f}
  function paint(){
    cols=palette();const any=pk.on.size>0,cnt=P.y.map(()=>[]);
    for(const f in P.p)cnt[P.p[f][0]].push(f);
    const lit=f=>!any||pk.on.has(P.p[f][0]);
    d3.select('#pkMap .pkc').selectAll('path').attr('fill',p=>lit(p.id)?cols[P.p[p.id][0]]:css('--mid')).attr('stroke',css('--surface')).attr('stroke-width',.35);
    d3.select('#pkMap .pks').attr('stroke',css('--surface'));
    $('pkLeg').innerHTML=P.y.map((y,i)=>`<button class="xg" data-i="${i}" aria-pressed="${pk.on.has(i)}" style="${any&&!pk.on.has(i)?'opacity:.45':''}" title="${fmt(cnt[i].length)} counties peaked in ${y}"><span class="sw" style="background:${cols[i]};margin:0;width:14px;height:14px"></span>${y}</button>`).join('');
    $('pkClr').hidden=!any;
    const now=P.y.length-1,n=Object.keys(P.p).length;let s;
    if(any){const ks=[...pk.on].sort((a,b)=>a-b),fs=ks.flatMap(k=>cnt[k]),pop=d3.sum(fs,f=>P.c[f][now]);
      s=`${fmt(fs.length)} ${fs.length===1?'county':'counties'} peaked in ${ks.map(k=>P.y[k]).join(', ')}. ${d3.format('.1%')(pop/P.us[now])} of Americans live in ${fs.length===1?'it':'them'} today.`}
    else{const mine=Object.keys(P.p).filter(f=>f.slice(0,2)===SFIPS[st.s]),m=d3.rollups(mine,v=>v.length,f=>P.p[f][0]).sort((a,b)=>b[1]-a[1]||a[0]-b[0])[0];
      s=`Each county is colored by the census year when it held its largest share of the U.S. population. Of ${fmt(n)} counties, ${fmt(cnt[now].length)} are at their peak now, and ${fmt(cnt[0].length)} peaked at the very first census, in 1790.`+(mine.length>1?(m[1]===mine.length?` All ${mine.length} of ${F.states[st.s]}’s counties peaked in ${P.y[m[0]]}.`:` In ${F.states[st.s]}, the most common peak is ${P.y[m[0]]} (${m[1]} of ${mine.length} counties).`):'')}
    $('pkSub').textContent=s;
    $('pkTbl').innerHTML='<thead><tr><th>Peak year</th><th class="n">Counties</th><th>Largest of them, then</th></tr></thead><tbody>'+P.y.map((y,i)=>{const top=cnt[i].slice().sort((a,b)=>P.c[b][i]-P.c[a][i]).slice(0,3);
      return `<tr${pk.on.has(i)?' style="font-weight:700"':''}><td><button class="xg" data-i="${i}" aria-pressed="${pk.on.has(i)}" style="font-weight:inherit;padding-left:0"><span class="sw" style="background:${cols[i]};margin:0"></span>${y}</button></td><td class="n">${fmt(cnt[i].length)}</td><td>${top.map(nm).join('; ')}</td></tr>`}).join('')+'</tbody>';
  }
  function labels(){const L=d3.select('#pkMap .pkb');L.selectAll('*').remove();$('pkBkN').hidden=!pk.bk;if(!pk.bk)return;
    const wide=$('pkMap').clientWidth>=700;
    $('pkBkN').textContent=wide?'White dots: books, films and shows set there, with when they take place.':'White dots: books, films and shows set there. Tap one for its title.';
    const g=L.selectAll('g').data(BOOKS.map(b=>({b,xy:H.proj([b[3],b[2]])})).filter(d=>d.xy)).join('g');
    g.append('circle').attr('r',wide?3.6:7).attr('fill','#fff').attr('stroke','#222').attr('stroke-width',1.2).style('cursor','help')
      .on('mousemove click',(e,d)=>showTip(e,`<b>${d.b[0]}</b><br>${d.b[1]}`)).on('mouseleave',hideTip);
    if(wide)g.append('text').attr('class','band-l').style('font-size','12px').style('font-weight',600).attr('text-anchor',d=>d.b[7]).each(function(d){
      const t=d3.select(this),x=d.b[5];[...d.b[4],`(${d.b[1]})`].forEach((l,i)=>t.append('tspan').attr('x',x).attr('y',d.b[6]+i*12.5).text(l))});
    place(d3.zoomTransform($('pkMap')))}
  function place(z){d3.select('#pkMap .pkb').selectAll('g').attr('transform',d=>`translate(${z.apply(d.xy)})`)}
  function line(){const f=pk.f,[k,firm]=P.p[f],now=P.y.length-1,el=$('pkLine');
    const D=P.y.map((y,i)=>({y,i,v:share(f,i)})),W=Math.max(300,el.clientWidth||520),Hh=250,mg={l:56,r:18,t:26,b:26};
    $('pkCH').textContent=`${nm(f)}: share of the U.S. population`;
    $('pkCS').innerHTML=(k===now?`At its peak now, with ${pShare(D[k].v)} of the country (${fmt(P.c[f][k])} people).`:`Peaked in ${P.y[k]} with ${pShare(D[k].v)} of the country (${est(f,k)?'about ':''}${fmt(P.c[f][k])} people). It has ${pShare(D[now].v)} now: ${P.c[f][now]>P.c[f][k]?'more people, but a smaller share':'fewer people and a smaller share'}.`)+(firm?'':' The peak year is a best estimate.');
    const x=d3.scaleLinear().domain([1790,2025]).range([mg.l,W-mg.r]),y=d3.scaleLinear().domain([0,D[k].v]).nice(4).range([Hh-mg.b,mg.t]);
    const svg=d3.select(el).attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();
    svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
    svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(0).tickFormat(v=>+(100*v).toPrecision(3)+'%')).call(g=>g.select('path').remove());
    svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(Math.min(8,W/70)).tickFormat(d3.format('d')));
    svg.append('path').datum(D).attr('fill','none').attr('stroke',css('--s1')).attr('stroke-width',2.2).attr('d',d3.line().x(d=>x(d.y)).y(d=>y(d.v)));
    svg.append('circle').attr('cx',x(P.y[k])).attr('cy',y(D[k].v)).attr('r',5.5).attr('fill',cols[k]).attr('stroke',css('--surface')).attr('stroke-width',2);
    const px=x(P.y[k]);svg.append('text').attr('class','band-l').attr('x',px).attr('y',y(D[k].v)-10).attr('text-anchor',px<mg.l+30?'start':px>W-mg.r-30?'end':'middle').style('font-weight',600).text(P.y[k]);
    const cr=svg.append('line').attr('y1',mg.t).attr('y2',Hh-mg.b).attr('stroke',css('--axis')).attr('opacity',0),dot=svg.append('circle').attr('r',4).attr('fill',css('--s1')).attr('stroke',css('--surface')).attr('stroke-width',2).attr('opacity',0);
    svg.append('rect').attr('x',mg.l-6).attr('y',0).attr('width',W-mg.l-mg.r+12).attr('height',Hh-mg.b).attr('fill','transparent')
      .on('mousemove click',e=>{const q=x.invert(d3.pointer(e)[0]),d=D.reduce((a,b)=>Math.abs(b.y-q)<Math.abs(a.y-q)?b:a);cr.attr('x1',x(d.y)).attr('x2',x(d.y)).attr('opacity',1);dot.attr('cx',x(d.y)).attr('cy',y(d.v)).attr('opacity',1);
        showTip(e,`<b>${yl(d.i)}</b><br>${pShare(d.v)} of the U.S.<br>${est(f,d.i)&&P.c[f][d.i]?'About ':''}${fmt(P.c[f][d.i])} people`)})
      .on('mouseleave',()=>{cr.attr('opacity',0);dot.attr('opacity',0);hideTip()});
  }
  // the county charted: the last one picked, or the state's largest whenever the page's state changes
  function follow(){const s=SFIPS[st.s];if(!pk.f||!P.p[pk.f]||pk.s!==s&&pk.f.slice(0,2)!==s){const now=P.y.length-1;pk.f=Object.keys(P.p).filter(f=>f.slice(0,2)===s).sort((a,b)=>P.c[b][now]-P.c[a][now])[0]}pk.s=s}
  window.drawPeak=function(){if(!P||!H||!H.paths||!F||$('tabPeople').hidden)return;
    if(!zoom){byF=Object.fromEntries(H.paths.map(p=>[p.id,p]));build();follow();paint();labels();outline();line();return}
    follow();paint();outline();line()};
  function load(){if(loading)return;loading=true;
    Promise.all([d3.json('peak.json?v=1'),window.histReady]).then(([p])=>{if(!H||!H.paths)throw new Error('no county outlines');P=p;
      const go=()=>F&&F.states?drawPeak():setTimeout(go,100);go()})
    .catch(e=>{console.error(e);$('pkSub').textContent='';$('pkBody').innerHTML='<div class="empty">The county peak map couldn’t be loaded.</div>'})}
  const io=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){io.disconnect();load()}},{rootMargin:'1200px'});io.observe($('pkCard'));
})();
