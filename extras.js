/* Companion visualizations & interactive tools for Where Americans Come From:
   1. IRS SOI Income Migration ("Follow the money")
   2. ACS Remote Work & Commuting (state, metro, county)
   3. CDC Health & Life Expectancy (state 2018-2021, US 1900-2021, leading causes)
   4. Compare & Find (Head-to-head state comparison + State/County matcher)
   5. Universal Quick Search (states, counties, metros) & shareable link button
*/
(function(){
  'use strict';
  const $=id=>document.getElementById(id);
  const fmtB=v=>{if(v==null)return'–';const a=Math.abs(v),s=v>=0?'+':'−';if(a>=1e6)return`${s}$${(a/1e6).toFixed(2)}B`;if(a>=1e3)return`${s}$${(a/1e3).toFixed(0)}M`;return`${s}$${fmt(Math.round(a))}k`};
  const fmtK=v=>v==null?'–':'$'+fmt(Math.round(v))+'k';
  const fmtD=v=>v==null?'–':'$'+fmt(Math.round(v));
  const p0=d3.format('.0%'), p1x=d3.format('.1%');

  /* ==================== 1. IRS SOI INCOME MIGRATION ==================== */
  let IRS=null;
  const irsSt={y:'2023-24',mode:'nat'};
  function loadIRS(){
    if(IRS){drawIRS();return}
    $('irsSub').innerHTML='<div class="skel" style="width:72%;height:16px"></div>';
    J('irs.json').then(d=>{
      IRS=d;
      setupIRS();
      drawIRS();
    }).catch(()=>{$('irsSub').textContent='The IRS income migration data couldn’t be loaded.'});
  }
  function setupIRS(){
    $('irsSt').innerHTML=F.states.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
    $('irsSt').onchange=e=>{st.s=+e.target.value;save();all()};
    const yopts=[['5yr','2019–24 (5-yr avg)'],...IRS.py.slice().reverse().map(y=>[y,y])];
    $('irsY').innerHTML=yopts.map(([v,l])=>`<option value="${v}">${l}</option>`).join('');
    irsSt.y=IRS.py[IRS.py.length-1];
    $('irsY').value=irsSt.y;
    $('irsY').onchange=e=>{irsSt.y=e.target.value;drawIRS()};
    $('irsMode').onclick=e=>{const b=e.target.closest('button');if(!b)return;irsSt.mode=b.dataset.v;drawIRS()};
  }
  function irsSpanIdx(){
    if(irsSt.y==='5yr')return IRS.py.map(y=>IRS.y.indexOf(y));
    return [IRS.y.indexOf(irsSt.y)];
  }
  function irsAgg(i,idxs){
    const s=IRS.s[i], n=idxs.length;
    const sum=arr=>d3.sum(idxs,k=>arr[k]||0);
    const inN1=sum(s.in_n1), inA=sum(s.in_agi), outN1=sum(s.out_n1), outA=sum(s.out_agi), stN1=sum(s.st_n1), stA=sum(s.st_agi);
    return {
      i, netA:(inA-outA)/n, inA:inA/n, outA:outA/n, inN1:inN1/n, outN1:outN1/n,
      avgIn:inN1?inA/inN1:null, avgOut:outN1?outA/outN1:null, avgStay:stN1?stA/stN1:null,
      gap:inN1&&outN1?(inA/inN1 - outA/outN1):null
    };
  }
  function drawIRS(){
    if(!IRS||!F||!paths)return;
    const s=st.s, name=F.states[s], idxs=irsSpanIdx(), n=idxs.length, lbl=irsSt.y==='5yr'?'2019–24 (annual average)':irsSt.y;
    $('irsSt').value=s;
    for(const b of $('irsMode').children)b.setAttribute('aria-pressed',b.dataset.v===irsSt.mode);
    const allA=d3.range(51).map(i=>irsAgg(i,idxs)), me=allA[s];
    const rkNet=allA.slice().sort((a,b)=>b.netA-a.netA);
    const myRank=1+rkNet.findIndex(x=>x.i===s);

    $('irsH').textContent=`Follow the money: ${name}’s income migration (${lbl})`;
    $('irsSub').textContent=`${name} ${me.netA>=0?'gained':'lost'} ${fmtB(me.netA).replace(/^[+−]/,'')} of income${n>1?' a year':''} from people moving between states (#${myRank} of 51). People moving in averaged ${fmtK(me.avgIn)} per tax return vs. ${fmtK(me.avgOut)} for those leaving.`;
    $('irsTiles').innerHTML=[
      [fmtB(me.netA),`Net income ${me.netA>=0?'gained':'lost'}${n>1?' a year':''}`,`#${myRank} of 51 states`],
      [fmtK(me.avgIn),'Average income of people moving in','per tax return'],
      [fmtK(me.avgOut),'Average income of people moving out','per tax return'],
      [fmtK(me.avgStay),'Average income of people who stayed','per tax return']
    ].map(([v,l,m])=>`<div class="tile"><b>${v}</b><span>${l}</span><span class="m">${m}</span></div>`).join('');

    const pick=i=>{st.s=i;save();all()};
    if(irsSt.mode==='nat'){
      const mx=d3.quantile(allA.map(x=>Math.abs(x.netA)).sort(d3.ascending),.96)||1;
      const col=v=>v>=0?d3.interpolateRgb(css('--mid'),css('--blue'))(Math.sqrt(Math.min(1,v/mx))):d3.interpolateRgb(css('--mid'),css('--red'))(Math.sqrt(Math.min(1,-v/mx)));
      mapSvg('irsMap',i=>col(allA[i].netA),i=>{const x=allA[i];return`<b>${F.states[i]}</b> (${lbl})<br>Net income: <b>${fmtB(x.netA)}</b><br>Moving in: ${fmtK(x.avgIn)} a return · Moving out: ${fmtK(x.avgOut)}<br><span class="m">Click to inspect</span>`},pick);
      ramp('irsRamp',[css('--red'),css('--mid'),css('--blue')],`${fmtB(-mx)} or less`,`${fmtB(mx)} or more`);
      $('irsTbl').innerHTML=`<thead><tr><th>#</th><th>State</th><th class="n">Net income</th><th class="n">Moving in, average</th><th class="n">Moving out, average</th></tr></thead><tbody>`+
        rkNet.map((x,k)=>`<tr data-s="${x.i}"${x.i===s?' style="font-weight:700;background:var(--mid)"':''}><td>${k+1}</td><td>${F.states[x.i]}</td><td class="n">${fmtB(x.netA)}</td><td class="n">${fmtK(x.avgIn)}</td><td class="n">${fmtK(x.avgOut)}</td></tr>`).join('')+'</tbody>';
    } else if(irsSt.mode==='gap'){
      const mx=d3.quantile(allA.map(x=>Math.abs(x.gap||0)).sort(d3.ascending),.95)||1;
      const col=v=>v==null?css('--grid'):v>=0?d3.interpolateRgb(css('--mid'),css('--blue'))(Math.sqrt(Math.min(1,v/mx))):d3.interpolateRgb(css('--mid'),css('--red'))(Math.sqrt(Math.min(1,-v/mx)));
      mapSvg('irsMap',i=>col(allA[i].gap),i=>{const x=allA[i];return`<b>${F.states[i]}</b> (${lbl})<br>People moving in vs. out: <b>${x.gap>=0?'+':'−'}${fmtK(Math.abs(x.gap)).slice(1)}</b> per return<br>In: ${fmtK(x.avgIn)} · Out: ${fmtK(x.avgOut)}`},pick);
      ramp('irsRamp',[css('--red'),css('--mid'),css('--blue')],`People leaving earn more (−$${Math.round(mx)}k)`,`People arriving earn more (+$${Math.round(mx)}k)`);
      const rkG=allA.slice().sort((a,b)=>(b.gap??-1e9)-(a.gap??-1e9));
      $('irsTbl').innerHTML=`<thead><tr><th>#</th><th>State</th><th class="n">Difference</th><th class="n">Moving in, average</th><th class="n">Moving out, average</th></tr></thead><tbody>`+
        rkG.map((x,k)=>`<tr data-s="${x.i}"${x.i===s?' style="font-weight:700;background:var(--mid)"':''}><td>${k+1}</td><td>${F.states[x.i]}</td><td class="n">${x.gap>=0?'+':'−'}$${Math.round(Math.abs(x.gap))}k</td><td class="n">${fmtK(x.avgIn)}</td><td class="n">${fmtK(x.avgOut)}</td></tr>`).join('')+'</tbody>';
    } else {
      // Selected state's pairwise net AGI corridors
      const ys=irsSt.y==='5yr'?IRS.py:[irsSt.y];
      const inA=new Float64Array(51), inN=new Float64Array(51), outA=new Float64Array(51), outN=new Float64Array(51);
      for(const y of ys)for(const [d,o,n1,n2,agi] of (IRS.p[y]||[])){
        if(d===s){inA[o]+=agi;inN[o]+=n1}
        if(o===s){outA[d]+=agi;outN[d]+=n1}
      }
      const rows=d3.range(51).filter(i=>i!==s).map(i=>({i,net:(inA[i]-outA[i])/ys.length,inA:inA[i]/ys.length,outA:outA[i]/ys.length,avgIn:inN[i]?inA[i]/inN[i]:null,avgOut:outN[i]?outA[i]/outN[i]:null}));
      const mx=d3.max(rows,r=>Math.abs(r.net))||1;
      const col=v=>v>=0?d3.interpolateRgb(css('--mid'),css('--blue'))(Math.sqrt(Math.min(1,v/mx))):d3.interpolateRgb(css('--mid'),css('--red'))(Math.sqrt(Math.min(1,-v/mx)));
      const byI=Object.fromEntries(rows.map(r=>[r.i,r]));
      mapSvg('irsMap',i=>i===s?css('--ink'):col(byI[i].net),i=>{if(i===s)return`<b>${name}</b>`;const r=byI[i];return`<b>${F.states[i]} ↔ ${name}</b><br>Net income for ${ABBR[s]}: <b>${fmtB(r.net)}</b><br>From ${ABBR[i]}: ${fmtB(r.inA).replace(/^\+/,'')} (${fmtK(r.avgIn)} a return)<br>To ${ABBR[i]}: ${fmtB(r.outA).replace(/^\+/,'')} (${fmtK(r.avgOut)} a return)`},pick);
      ramp('irsRamp',[css('--red'),css('--mid'),css('--blue')],`${ABBR[s]} loses income`,`${ABBR[s]} gains income`);
      rows.sort((a,b)=>Math.abs(b.net)-Math.abs(a.net));
      $('irsTbl').innerHTML=`<thead><tr><th>#</th><th>Partner state</th><th class="n">Net for ${ABBR[s]}</th><th class="n">Arrivals’ average</th><th class="n">Leavers’ average</th></tr></thead><tbody>`+
        rows.slice(0,20).map((r,k)=>`<tr data-s="${r.i}"><td>${k+1}</td><td>${F.states[r.i]}</td><td class="n">${fmtB(r.net)}</td><td class="n">${fmtK(r.avgIn)}</td><td class="n">${fmtK(r.avgOut)}</td></tr>`).join('')+'</tbody>';
    }
    $('irsTbl').onclick=e=>{const tr=e.target.closest('tr[data-s]');if(tr)pick(+tr.dataset.s)};

    // Annual net AGI bar chart (2011-12 through 2023-24)
    const S=IRS.s[s], D=IRS.y.map((y,k)=>({y,net:(S.in_agi[k]-S.out_agi[k])/1e6,inAvg:S.in_n1[k]?S.in_agi[k]/S.in_n1[k]:null,outAvg:S.out_n1[k]?S.out_agi[k]/S.out_n1[k]:null}));
    $('irsTH').textContent=`${name}’s income gained or lost each year from state-to-state moves, ${IRS.y[0]} to ${IRS.y[IRS.y.length-1]}`;
    const W=Math.max(320,$('irsTrend').clientWidth||900), Hh=210, mg={l:62,r:16,t:12,b:28};
    const x=d3.scaleBand().domain(D.map(d=>d.y)).range([mg.l,W-mg.r]).padding(.22);
    const lim=d3.max(D,d=>Math.abs(d.net))||1;
    const y=d3.scaleLinear().domain([-lim*1.12,lim*1.12]).nice().range([Hh-mg.b,mg.t]);
    const svg=d3.select('#irsTrend').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();
    svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
    svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(v=>(v>0?'+':v<0?'−':'')+'$'+Math.abs(v).toFixed(lim<2?1:0)+'B').tickSize(0)).call(g=>g.select('path').remove());
    svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).tickFormat(v=>W<580?v.slice(2,4)+'–'+v.slice(5):v));
    svg.append('line').attr('x1',mg.l).attr('x2',W-mg.r).attr('y1',y(0)).attr('y2',y(0)).attr('stroke',css('--ink')).attr('stroke-width',1);
    svg.selectAll('rect.bar').data(D).join('rect').attr('class','bar')
      .attr('x',d=>x(d.y)).attr('width',x.bandwidth())
      .attr('y',d=>d.net>=0?y(d.net):y(0)).attr('height',d=>Math.max(1.5,Math.abs(y(d.net)-y(0))))
      .attr('rx',2).attr('fill',d=>d.net>=0?css('--blue'):css('--red')).attr('opacity',d=>d.y===irsSt.y||irsSt.y==='5yr'&&IRS.py.includes(d.y)?1:.65)
      .on('mousemove',(e,d)=>showTip(e,`<b>${name}, ${d.y}</b><br>Net income: <b>${fmtB(d.net*1e6)}</b><br>Moving in: ${fmtK(d.inAvg)} a return · Moving out: ${fmtK(d.outAvg)}`))
      .on('mouseleave',hideTip);
  }

  /* ==================== 2. REMOTE WORK & COMMUTING ==================== */
  let CO=null, COC=null;
  const coSt={m:localStorage.wacCoM||'wfh'};
  const COM={
    wfh:{l:'Worked from home (%)',v:c=>c[0]?c[3]/c[0]:null,f:p1x},
    min:{l:'Mean commute time (minutes)',v:c=>c[4]!=null?c[4]/10:null,f:v=>v==null?'–':v.toFixed(1)+' min'},
    tr:{l:'Public transit (%)',v:c=>c[0]?c[2]/c[0]:null,f:p1x},
    da:{l:'Drove alone (%)',v:c=>c[0]?c[1]/c[0]:null,f:p1x},
    s60:{l:'Super-commuters (60+ min, %)',v:c=>c[5]!=null?c[5]/1000:null,f:p1x}
  };
  function loadCommute(){
    if(CO){drawCommute();return}
    $('coSub').innerHTML='<div class="skel" style="width:65%;height:16px"></div>';
    Promise.all([J('commute.json'),J('commute_cty.json')]).then(([a,b])=>{
      CO=a;COC=b;COC.ix=Object.fromEntries(b.f.map((f,i)=>[f,i]));
      $('coM').innerHTML=Object.entries(COM).map(([k,v])=>`<option value="${k}">${v.l}</option>`).join('');
      $('coM').value=coSt.m;
      $('coM').onchange=e=>{coSt.m=e.target.value;localStorage.wacCoM=coSt.m;drawCoMap()};
      drawCommute();
    }).catch(()=>{$('coSub').textContent='The commuting data couldn’t be loaded.'});
  }
  function coVec(){
    if(!CO||!SO||typeof soPlace!=='function')return{v:CO?CO.us:null,nm:'the United States',sf:null,us:true};
    const P=soPlace();
    if(so.p==='us')return{v:CO.us,nm:'the United States',sf:null,us:true};
    if(so.p.startsWith('s:'))return{v:CO.st[P.st],nm:P.name,sf:P.st,us:false};
    if(so.p.startsWith('c:')){
      const cf=so.p.slice(2), ci=COC.ix[cf], c=ci!=null?COC.s[ci]:null;
      if(c){
        const tot=c[0], da=c[1], tr=c[2], wfh=c[3], mean=c[4]!=null?c[4]/10:null, s60=c[5]!=null?c[5]/1000:null;
        return{cty:true,v:[tot,da,0,tr,0,0,Math.max(0,tot-da-tr-wfh),wfh,mean?mean*(tot-wfh):0,0,0,0,0,s60?s60*(tot-wfh):0],mean,s60,nm:P.name,sf:P.st,us:false};
      }
    }
    if(so.p.startsWith('m:')){
      const mi=+so.p.slice(2);
      return{v:CO.mt[mi]||CO.st[P.st],nm:H.metros[mi].n+(so.a?' (metro area)':''),sf:P.st,us:false};
    }
    return{v:CO.st[P.st]||CO.us,nm:P.name,sf:P.st,us:false};
  }
  function drawCommute(){
    if(!CO){loadCommute();return}
    if($('tabHome').hidden)return;
    const {v,nm,sf,us,cty,mean,s60}=coVec(), u=CO.us;
    if(!v||!v[0]){$('coSub').textContent='No commuting figures for this place.';return}
    const stat=(a,cm,cs)=>{const tot=a[0]||1, cmtr=Math.max(1,tot-a[7]), tt=d3.sum(a.slice(9,14))||1;
      return{wfh:a[7]/tot,da:a[1]/tot,cp:a[2]/tot,tr:a[3]/tot,wk:a[5]/tot,bk:(a[4]+a[6])/tot,
        min:cm!=null?cm:(a[8]?a[8]/cmtr:null), s60:cs!=null?cs:(a[13]/tt),
        tb:[a[9]/tt,a[10]/tt,a[11]/tt,a[12]/tt,a[13]/tt]}};
    const T=stat(v,mean,s60), U=stat(u);
    $('coH').textContent=`Remote work and commuting: ${nm}`;
    $('coSub').textContent=`${p1x(T.wfh)} of workers 16+ worked from home in 2020–2024${us?'':` (U.S. ${p1x(U.wfh)})`}; average one-way commute ${T.min!=null?T.min.toFixed(1)+' minutes':'–'}${us?'':` (U.S. ${U.min.toFixed(1)} min)`}.`;
    $('coTiles').innerHTML=[
      [p1x(T.wfh),'Worked from home',p1x(U.wfh)],
      [p1x(T.da),'Drove alone',p1x(U.da)],
      [p1x(T.tr),'Public transit',p1x(U.tr)],
      [T.min!=null?T.min.toFixed(1)+' min':'–','Mean commute time',U.min.toFixed(1)+' min'],
      [p1x(T.s60),'Commute 60+ min',p1x(U.s60)]
    ].map(([val,l,uv])=>`<div class="tile"><b>${val}</b><span>${l}</span>${us?'':`<span class="m">U.S. ${uv}</span>`}</div>`).join('');

    if(cty){
      bars('coMode',['Drove alone','Worked from home','Public transit','Carpool / walk / other'],[T.da,T.wfh,T.tr,Math.max(0,1-T.da-T.wfh-T.tr)],
        [U.da,U.wfh,U.tr,Math.max(0,1-U.da-U.wfh-U.tr)],p1x);
      bars('coTime',['Under 60 min','60+ min (super-commute)'],[1-T.s60,T.s60],[1-U.s60,U.s60],p1x);
    } else {
      bars('coMode',['Drove alone','Worked from home','Carpooled','Public transit','Walked','Bike / other'],[T.da,T.wfh,T.cp,T.tr,T.wk,T.bk],us?null:[U.da,U.wfh,U.cp,U.tr,U.wk,U.bk],p1x);
      bars('coTime',['Under 15 min','15–29 min','30–44 min','45–59 min','60+ min'],T.tb,us?null:U.tb,p0);
    }

    // Annual WFH trend 2021-2024 (state vs US)
    const yrs=CO.yr, uW=CO.wfh.us, sW=sf?CO.wfh.st[sf]:null, sNm=sf?F.states[SFIPS.indexOf(sf)]:'United States';
    $('coTrH').textContent=`Post-pandemic remote work shift, ${yrs[0]}–${yrs[yrs.length-1]}: ${sNm}${sf&&!so.p.startsWith('s:')?' (statewide)':''}`;
    $('coTrLeg').innerHTML=(sW?`<span><span class="sw" style="background:${css('--s1')}"></span>${sNm}</span>`:'')+`<span><span class="sw" style="background:${css('--ink')}"></span>United States (${p1x(uW[0])} → ${p1x(uW[uW.length-1])})</span>`;
    const W=Math.max(300,$('coTrend').clientWidth||800), Hh=185, mg={l:46,r:24,t:12,b:26};
    const allV=[...uW,...(sW||[])].filter(x=>x!=null);
    const x=d3.scaleLinear().domain(d3.extent(yrs)).range([mg.l,W-mg.r]), y=d3.scaleLinear().domain([0,Math.max(.22,d3.max(allV)*1.15)]).nice().range([Hh-mg.b,mg.t]);
    const svg=d3.select('#coTrend').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();
    svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
    svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(4).tickFormat(p0).tickSize(0)).call(g=>g.select('path').remove());
    svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).tickValues(yrs).tickFormat(d3.format('d')));
    const ln=d3.line().x((d,i)=>x(yrs[i])).y(d=>y(d));
    svg.append('path').datum(uW).attr('fill','none').attr('stroke',css('--ink')).attr('stroke-width',2).attr('stroke-dasharray',sW?'5 3':null).attr('d',ln);
    svg.selectAll('circle.u').data(uW).join('circle').attr('cx',(d,i)=>x(yrs[i])).attr('cy',d=>y(d)).attr('r',3.5).attr('fill',css('--ink'));
    if(sW){
      svg.append('path').datum(sW).attr('fill','none').attr('stroke',css('--s1')).attr('stroke-width',2.6).attr('d',ln);
      svg.selectAll('circle.s').data(sW).join('circle').attr('cx',(d,i)=>x(yrs[i])).attr('cy',d=>y(d)).attr('r',4).attr('fill',css('--s1'));
      svg.selectAll('text.sl').data(sW).join('text').attr('x',(d,i)=>x(yrs[i])+(i?0:7)).attr('y',(d,i)=>d<uW[i]?y(d)+16:y(d)-8).attr('text-anchor',(d,i)=>i?'middle':'start').attr('font-size',11.5).attr('font-weight',600).attr('fill',css('--s1')).text(p1x);
    }
    svg.append('rect').attr('x',mg.l).attr('y',mg.t).attr('width',W-mg.l-mg.r).attr('height',Hh-mg.t-mg.b).attr('fill','transparent')
      .on('mousemove',e=>{const [px]=d3.pointer(e),yr=yrs.reduce((a,b)=>Math.abs(x(b)-px)<Math.abs(x(a)-px)?b:a),j=yrs.indexOf(yr);
        showTip(e,`<b>${yr} (ACS 1-year)</b><br>`+(sW?`<span class="sw" style="background:${css('--s1')}"></span>${sNm}: <b>${p1x(sW[j])}</b><br>`:'')+`<span class="sw" style="background:${css('--ink')}"></span>U.S.: ${p1x(uW[j])}`)}).on('mouseleave',hideTip);
    drawCoMap();
  }
  function drawCoMap(){
    if(!COC||!H||!H.paths)return;
    const M=COM[coSt.m]||COM.wfh, vals=COC.s.map(c=>c?M.v(c):null), ok=vals.filter(v=>v!=null).sort(d3.ascending);
    const lo=d3.quantile(ok,.03), hi=d3.quantile(ok,.97);
    const col=d3.scaleSequential(d3.interpolateRgb(css('--seq0'),css('--seq1'))).domain([lo,hi]).clamp(true);
    ramp('coRamp',d3.range(0,1.01,.25).map(t=>col(lo+t*(hi-lo))),M.f(lo)+' or less',M.f(hi)+' or more');
    const svg=d3.select('#coMap').attr('viewBox','0 0 960 580');svg.selectAll('*').remove();
    const sel=new Set((typeof soPlace==='function'?soPlace().cty:null)||[]);
    svg.append('g').selectAll('path').data(H.paths).join('path').attr('d',p=>p.d).attr('fill',p=>{const i=COC.ix[p.id],v=i==null?null:vals[i];return v==null?css('--mid'):col(v)})
      .attr('stroke',css('--surface')).attr('stroke-width',.25).style('cursor','pointer')
      .on('mousemove',(e,p)=>{const i=COC.ix[p.id],c=i==null?null:COC.s[i];
        showTip(e,`<b>${p.name}, ${sAb(p.id)}</b><br>${c?`${M.l}: <b>${M.f(vals[i])}</b><br>WFH: ${p1x(c[3]/c[0])} · Commute: ${c[4]!=null?(c[4]/10).toFixed(1)+' min':'–'}<br><span class="m">Click to pick this county</span>`:'No figure'}`);
        d3.select(e.currentTarget).attr('stroke',css('--ink')).attr('stroke-width',1.2).raise()})
      .on('mouseleave',e=>{hideTip();d3.select(e.currentTarget).attr('stroke',css('--surface')).attr('stroke-width',.25)})
      .on('click',(e,p)=>{if(COC.ix[p.id]==null)return;soGo('st','c:'+p.id);$('hoCard').scrollIntoView({behavior:'smooth'})});
    svg.append('g').selectAll('path').data(paths).join('path').attr('d',p=>p.d).attr('fill','none').attr('stroke',css('--ink')).attr('stroke-width',.6).attr('stroke-opacity',.55).style('pointer-events','none');
    if(sel.size&&so.p!=='us')svg.append('g').selectAll('path').data(H.paths.filter(p=>sel.has(p.id))).join('path').attr('d',p=>p.d).attr('fill','none').attr('stroke',css('--ink')).attr('stroke-width',1.6).style('pointer-events','none');
  }
  window.drawCommute=drawCommute;

  /* ==================== 3. HEALTH & LIFE EXPECTANCY ==================== */
  let HL=null;
  const hlSt={y:3,sex:'T',c:0,hm:'sex'};
  function loadHealth(silent){
    if(HL){window._HL=HL;if(!silent&&!$('tabHealth').hidden)drawHealth();if(VI&&!$('tabVice').hidden)drawVice();return Promise.resolve(HL)}
    if(!silent)$('hlSub').innerHTML='<div class="skel" style="width:65%;height:16px"></div>';
    return J('health.json').then(d=>{
      HL=d;window._HL=d;setupHealth();
      if(!silent&&!$('tabHealth').hidden)drawHealth();
      if(VI&&!$('tabVice').hidden)drawVice();
      return d;
    }).catch(()=>{if(!silent)$('hlSub').textContent='The health data couldn’t be loaded.'});
  }
  window.loadHealth=loadHealth;
  function setupHealth(){
    if($('hlSt').options.length)return;
    $('hlSt').innerHTML=F.states.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
    $('hlSt').onchange=e=>{st.s=+e.target.value;save();drawHealth()};
    $('hlY').innerHTML=HL.ley.map((y,i)=>`<option value="${i}">${y}</option>`).reverse().join('');
    $('hlY').value=hlSt.y;
    $('hlY').onchange=e=>{hlSt.y=+e.target.value;drawHealth()};
    $('hlSex').onclick=e=>{const b=e.target.closest('button');if(!b)return;hlSt.sex=b.dataset.v;drawHealth()};
    $('hlHistMode').onclick=e=>{const b=e.target.closest('button');if(!b)return;hlSt.hm=b.dataset.v;drawHealthHist()};
    $('hlCause').innerHTML=HL.ck.map((c,i)=>`<option value="${i}">${c}</option>`).join('');
    $('hlCause').onchange=e=>{hlSt.c=+e.target.value;drawHealthCauses()};
  }
  function drawHealth(){
    if(!HL||!F||!paths)return;
    const s=st.s, name=F.states[s], yi=hlSt.y, yr=HL.ley[yi], sx=hlSt.sex;
    $('hlSt').value=s;$('hlY').value=yi;
    for(const b of $('hlSex').children)b.setAttribute('aria-pressed',b.dataset.v===sx);
    const vals=d3.range(51).map(i=>HL.le.st[i][sx][yi]);
    const usv=HL.le.us[sx][yi], myv=vals[s], diff19=HL.le.st[s][sx][3]-HL.le.st[s][sx][1];
    const rk=d3.range(51).sort((a,b)=>vals[b]-vals[a]);
    const myRk=1+rk.indexOf(s);
    const sxL=sx==='T'?'all residents':sx==='F'?'women':'men';

    $('hlH').textContent=`Life expectancy at birth: ${name} (${yr})`;
    $('hlSub').textContent=`In ${yr}, life expectancy for ${sxL} in ${name} was ${myv.toFixed(1)} years (#${myRk} of 51, U.S. ${usv.toFixed(1)}). Highest: ${F.states[rk[0]]} (${vals[rk[0]].toFixed(1)}); lowest: ${F.states[rk[50]]} (${vals[rk[50]].toFixed(1)}).`;
    $('hlTiles').innerHTML=[
      [`${myv.toFixed(1)} yrs`,`${name} (${yr}, ${sxL})`,`#${myRk} of 51 · U.S. ${usv.toFixed(1)}`],
      [`${diff19>=0?'+':'−'}${Math.abs(diff19).toFixed(1)} yrs`,'2019 → 2021 change',`U.S. ${(HL.le.us[sx][3]-HL.le.us[sx][1]).toFixed(1)} yrs`],
      [`${HL.le.st[s].F[yi].toFixed(1)} yrs`,`Women (${yr})`,`U.S. ${HL.le.us.F[yi].toFixed(1)} yrs`],
      [`${HL.le.st[s].M[yi].toFixed(1)} yrs`,`Men (${yr})`,`U.S. ${HL.le.us.M[yi].toFixed(1)} yrs`]
    ].map(([v,l,m])=>`<div class="tile"><b>${v}</b><span>${l}</span><span class="m">${m}</span></div>`).join('');

    const lo=d3.min(vals), hi=d3.max(vals);
    const lim=Math.max(hi-usv,usv-lo), col=v=>d3.interpolateRgb(css('--mid'),css(v>=usv?'--blue':'--red'))(Math.min(1,Math.abs(v-usv)/lim));
    const pick=i=>{st.s=i;save();drawHealth()};
    mapSvg('hlMap',i=>col(vals[i]),i=>`<b>${F.states[i]} (${yr})</b><br>Life expectancy (${sxL}): <b>${vals[i].toFixed(1)} yrs</b> (#${1+rk.indexOf(i)})<br>2019: ${HL.le.st[i][sx][1].toFixed(1)} → 2021: ${HL.le.st[i][sx][3].toFixed(1)}`,pick);
    ramp('hlRamp',[css('--red'),css('--mid'),css('--blue')],`${(usv-lim).toFixed(1)} yrs`,`${(usv+lim).toFixed(1)} yrs (gray: near the U.S. figure, ${usv.toFixed(1)})`);
    $('hlTbl').innerHTML=`<thead><tr><th>#</th><th>State</th><th class="n">${yr}</th><th class="n">2019–21 change</th></tr></thead><tbody>`+
      rk.map((i,k)=>{const ch=HL.le.st[i][sx][3]-HL.le.st[i][sx][1];return`<tr data-s="${i}"${i===s?' style="font-weight:700;background:var(--mid)"':''}><td>${k+1}</td><td>${F.states[i]}</td><td class="n">${vals[i].toFixed(1)}</td><td class="n">${ch>=0?'+':'−'}${Math.abs(ch).toFixed(1)}</td></tr>`}).join('')+'</tbody>';
    $('hlTbl').onclick=e=>{const tr=e.target.closest('tr[data-s]');if(tr)pick(+tr.dataset.s)};
    drawHealthHist();
    drawHealthCauses();
  }
  function drawHealthHist(){
    const mode=hlSt.hm||'sex';
    if($('hlHistMode'))for(const b of $('hlHistMode').children)b.setAttribute('aria-pressed',b.dataset.v===mode);
    // us_hist row: [year, T, M, F, W, B, H, A, N]
    const allD=HL.us_hist, isZoom=mode==='race19';
    const D=isZoom?allD.filter(d=>d[0]>=2019):allD;
    const S=mode==='sex'
      ?[['Women',3,'--s5',1.9],['All Americans',1,'--ink',2.6],['Men',2,'--s3',1.9]]
      :mode==='race'
        ?[['Asian (2019–24)',7,'--s7',2.2],['Hispanic (2019–24)',6,'--s4',2.2],['White',4,'--s1',2.2],['All Americans',1,'--ink',1.8],['Black',5,'--s2',2.2],['Am. Indian / AK Native (2019–24)',8,'--s3',2.2]]
        :[['Asian',7,'--s7',2.6],['Hispanic',6,'--s4',2.6],['White',4,'--s1',2.6],['All Americans',1,'--ink',1.8],['Black',5,'--s2',2.6],['Am. Indian / AK Native',8,'--s3',2.6]];
    $('hlHistH').textContent=isZoom?'U.S. life expectancy by race & Hispanic origin (2019–2024)':mode==='race'?'A century of U.S. life expectancy by race (1900–2024)':'A century of U.S. life expectancy (1900–2024)';
    $('hlHistSub').textContent=isZoom
      ?'COVID-19 hit every group in 2020–21 — steepest for American Indian/Alaska Native (−6.2 yrs) and Hispanic (−4.1 yrs) Americans — followed by a broad recovery through 2024.'
      :mode==='race'
        ?'The Black–White life expectancy gap narrowed dramatically from 14.6 years in 1900 to 4.1 years in 2024. Separate NCHS tables for Asian, Hispanic, and AIAN groups start in 2019.'
        :'Life expectancy at birth in the United States, overall and by sex, highlighting the 1918 influenza and 2020–21 COVID-19 pandemics. Reached a record 79.0 years in 2024.';
    $('hlHistLeg').innerHTML=S.map(([l,,c])=>`<span><span class="sw" style="background:${css(c)}"></span>${l}</span>`).join('');
    const W=Math.max(320,$('hlHist').clientWidth||900), Hh=isZoom?295:265, mg={l:46,r:isZoom?138:24,t:28,b:28};
    const x=d3.scaleLinear().domain([D[0][0],D[D.length-1][0]]).range([mg.l,W-mg.r]);
    const y=d3.scaleLinear().domain(isZoom?[63,89]:[30,90]).range([Hh-mg.b,mg.t]);
    const svg=d3.select('#hlHist').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();

    // Pandemic highlight bands (1918 flu + 2020-2021 COVID-19) with labels safely above top margin
    const band=(y0,y1,lbl,subLbl,align)=>{
      const x0=x(y0)-2, x1=x(y1)+2;
      svg.append('rect').attr('x',x0).attr('y',mg.t).attr('width',Math.max(4,x1-x0)).attr('height',Hh-mg.t-mg.b).attr('fill',css('--red')).attr('opacity',.11);
      svg.append('text').attr('x',align==='end'?x1:x0+2).attr('y',11).attr('text-anchor',align||'start').attr('font-size',11).attr('font-weight',650).attr('fill',css('--red')).text(lbl+(subLbl?' · '+subLbl:''));
    };
    if(!isZoom)band(1918,1918,'1918 flu','39.1 yrs','start');
    band(2020,2021,'COVID-19','2020–21',isZoom?'start':'end');

    svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
    svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(d=>d+' yrs').tickSize(0)).call(g=>g.select('path').remove());
    svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(isZoom?6:Math.min(12,W/70)).tickValues(isZoom?[2019,2020,2021,2022,2023,2024]:null).tickFormat(d3.format('d')));

    const lastRow=D[D.length-1], endLabs=[];
    for(const [lab,idx,c,sw] of S){
      const pts=D.filter(d=>d[idx]!=null);
      if(!pts.length)continue;
      // Split segments if a gap > 2 years (e.g. 2017->2019)
      const segs=[];let cur=[];
      for(const p of pts){if(cur.length&&p[0]-cur[cur.length-1][0]>2){segs.push(cur);cur=[]}cur.push(p)}
      if(cur.length)segs.push(cur);
      for(const sg of segs){
        svg.append('path').datum(sg).attr('fill','none').attr('stroke',css(c)).attr('stroke-width',sw)
          .attr('stroke-dasharray',idx===1&&mode!=='sex'?'4 3':null)
          .attr('d',d3.line().x(d=>x(d[0])).y(d=>y(d[idx])));
      }
      if(isZoom){
        svg.selectAll(null).data(pts).join('circle').attr('cx',d=>x(d[0])).attr('cy',d=>y(d[idx])).attr('r',3.4).attr('fill',css(c));
        if(lastRow[idx]!=null)endLabs.push({lab:lab.replace('Am. Indian / AK Native','AIAN').replace('All Americans','All U.S.'),v:lastRow[idx],y:y(lastRow[idx]),c:css(c)});
      }
    }
    if(isZoom&&endLabs.length){
      endLabs.sort((a,b)=>a.y-b.y);
      for(let i=1;i<endLabs.length;i++)if(endLabs[i].y-endLabs[i-1].y<14)endLabs[i].y=endLabs[i-1].y+14;
      for(const e of endLabs)svg.append('text').attr('x',x(2024)+8).attr('y',e.y+4).attr('font-size',11.5).attr('font-weight',650).attr('fill',e.c).text(`${e.lab} ${e.v.toFixed(1)}`);
    }

    const cross=svg.append('line').attr('y1',mg.t).attr('y2',Hh-mg.b).attr('stroke',css('--axis')).attr('opacity',0);
    svg.append('rect').attr('x',mg.l).attr('y',mg.t).attr('width',W-mg.l-mg.r).attr('height',Hh-mg.t-mg.b).attr('fill','transparent')
      .on('mousemove',e=>{const [px]=d3.pointer(e),yv=x.invert(px),d=D.reduce((a,b)=>Math.abs(b[0]-yv)<Math.abs(a[0]-yv)?b:a);
        cross.attr('x1',x(d[0])).attr('x2',x(d[0])).attr('opacity',1);
        const lines=S.filter(([,idx])=>d[idx]!=null).map(([l,idx,c])=>`<span class="sw" style="background:${css(c)}"></span>${l.replace(/ \(2019–24\)/,'')}: <b>${d[idx].toFixed(1)} yrs</b>`);
        showTip(e,`<b>${d[0]} (U.S.)</b>${d[0]===2020||d[0]===2021?' <span class="m">· COVID-19 pandemic</span>':d[0]===1918?' <span class="m">· 1918 flu pandemic</span>':''}<br>${lines.join('<br>')}`)})
      .on('mouseleave',()=>{cross.attr('opacity',0);hideTip()});
  }
  function drawHealthCauses(){
    if(!HL)return;
    const s=st.s, name=F.states[s], ci=hlSt.c;
    $('hlCause').value=ci;
    const a17=HL.aadr17.st[s], u17=HL.aadr17.us, a99=HL.aadr99.st[s];
    $('hlLCH').textContent=`Leading causes of death: ${name}`;
    $('hlLCS').textContent=`Age-adjusted death rate from all causes in ${name}: ${a17} per 100,000 (U.S. ${u17}; down from ${a99} in 1999). Tap any cause bar or pick from the menu to map it.`;
    $('hlBarH').textContent=`Top 10 causes in ${name} vs. U.S. (per 100,000)`;
    const vals=HL.lc.map(x=>x.st[s]||0), uvals=HL.lc.map(x=>x.us||0);
    // Custom clickable bars
    const W=Math.max(260,$('hlBars').clientWidth||440), n=HL.ck.length, rh=26, Hh=n*rh+6, lw=Math.min(W*.48,175);
    const mx=d3.max([...vals,...uvals])*1.08||1, x=d3.scaleLinear().domain([0,mx]).range([0,W-lw-(W>=330?124:48)]);
    const svg=d3.select('#hlBars').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();
    HL.ck.forEach((l,i)=>{const y=3+i*rh, g=svg.append('g').style('cursor','pointer').on('click',()=>{hlSt.c=i;drawHealthCauses()});
      if(i===ci)g.append('rect').attr('x',0).attr('y',y).attr('width',W).attr('height',rh).attr('fill',css('--grid')).attr('rx',4);
      g.append('text').attr('x',lw-8).attr('y',y+15).attr('text-anchor','end').attr('font-size',12.5).attr('font-weight',i===ci?700:400).attr('fill',css('--ink')).text(l);
      g.append('rect').attr('x',lw).attr('y',y+3).attr('width',x(vals[i])).attr('height',rh-8).attr('fill',css(i===ci?'--s2':'--s1')).attr('opacity',.85);
      g.append('line').attr('x1',lw+x(uvals[i])).attr('x2',lw+x(uvals[i])).attr('y1',y).attr('y2',y+rh-2).attr('stroke',css('--ink')).attr('stroke-width',1.8);
      barVal(g,lw+Math.max(x(vals[i]),x(uvals[i]))+6,y+15,vals[i].toFixed(1),W>=330?`U.S. ${uvals[i].toFixed(1)}`:'');
      g.append('rect').attr('x',0).attr('y',y).attr('width',W).attr('height',rh).attr('fill','transparent')
        .on('mousemove',e=>showTip(e,`<b>${l}</b><br>${name}: ${vals[i].toFixed(1)} per 100k<br>U.S.: ${uvals[i].toFixed(1)} per 100k<br><span class="m">Click to map across states</span>`)).on('mouseleave',hideTip);
    });
    const C=HL.lc[ci], ok=C.st.filter(v=>v!=null).sort(d3.ascending), lo=ok[0], hi=ok[ok.length-1];
    const col=d3.scaleSequential(d3.interpolateRgb(css('--seq0'),css('--seq1'))).domain([lo,hi]);
    $('hlCMapH').textContent=`${HL.ck[ci]}: age-adjusted rate per 100,000`;
    mapSvg('hlCMap',i=>C.st[i]==null?css('--mid'):col(C.st[i]),i=>`<b>${F.states[i]}</b><br>${HL.ck[ci]}: <b>${C.st[i]}</b> per 100k<br><span class="m">U.S.: ${C.us}</span>`,i=>{st.s=i;save();drawHealth()});
    ramp('hlCRamp',d3.range(0,1.01,.25).map(t=>col(lo+t*(hi-lo))),lo.toFixed(1),hi.toFixed(1));
  }

  /* ==================== 3B. ANIMATED ECONOMY INDUSTRY BUBBLE CHART (1997-2025) ==================== */
  const SECT_SH=['Ag & Mining','Utilities','Construction','Manufacturing','Trade','Transport','Information','Finance','Real estate','Prof. services','Health & Ed','Leisure','Other svcs','Government'];
  let bubTimer=null, bubCtx=null, bubPos=null;
  const bubSt={gi:null,sz:'sh'};
  function stopBubPlay(){
    clearInterval(bubTimer);bubTimer=null;
    if($('eBubPlay')){$('eBubPlay').textContent='▶';$('eBubPlay').setAttribute('aria-label','Play industry years')}
  }
  window.stopBubPlay=stopBubPlay;
  function wireBubbles(){
    if($('eBubYR')._wired)return;
    $('eBubYR')._wired=true;
    $('eBubYR').oninput=e=>{stopBubPlay();bubSt.gi=+e.target.value;renderBubbles(false)};
    $('eBubSz').onclick=e=>{const b=e.target.closest('button');if(!b)return;bubSt.sz=b.dataset.v;renderBubbles(true)};
    $('eBubPlay').onclick=()=>{
      if(bubTimer){stopBubPlay();return}
      if(!E)return;
      if(bubSt.gi==null||bubSt.gi>=E.gy.length-1)bubSt.gi=0;
      $('eBubPlay').textContent='❚❚';$('eBubPlay').setAttribute('aria-label','Pause');
      const step=()=>{renderBubbles(true);if(bubSt.gi>=E.gy.length-1){stopBubPlay();return}bubSt.gi++};
      step();
      bubTimer=setInterval(step,420);
    };
  }
  window.drawEconBubbles=function(A,name,isUS,gy){
    if(!E)return;
    wireBubbles();
    const samePlace=bubCtx&&bubCtx.name===name;
    bubCtx={A,name,isUS};
    $('eBubYR').max=E.gy.length-1;
    if(!bubTimer)bubSt.gi=E.gy.indexOf(gy);
    if(bubSt.gi<0)bubSt.gi=E.gy.length-1;
    if(!samePlace)bubPos=null;
    renderBubbles(false);
  };
  function renderBubbles(animate){
    if(!E||!bubCtx)return;
    const {A,name,isUS}=bubCtx, g=bubSt.gi, gy=E.gy[g], tot=A.gdp[g]||1, tot0=A.gdp[0]||1, ut=E.us.gdp[g]||1;
    $('eBubYR').value=g;$('eBubYL').textContent=gy;
    for(const b of $('eBubSz').children)b.setAttribute('aria-pressed',b.dataset.v===bubSt.sz);
    $('eIH').textContent=`${name}’s economy by industry, ${gy} (${big(tot*1e6)} GDP)`;

    const W=Math.max(320,$('eBub').clientWidth||820), Hh=W<540?440:410;
    const maxV=bubSt.sz==='sh'
      ?Math.max(25,d3.max(E.sect,(_,j)=>d3.max(E.gy,(__,k)=>A.ind[j][k]!=null&&A.gdp[k]?A.ind[j][k]/A.gdp[k]*100:0))||25)
      :(d3.max(E.sect,(_,j)=>d3.max(E.gy,(__,k)=>A.ind[j][k]||0))||1);
    const maxR=Math.min(W,Hh)*0.195, minR=13;
    const rScale=d3.scaleSqrt().domain([0,maxV]).range([minR,maxR]);

    const nodes=E.sect.map((full,j)=>{
      const v=A.ind[j][g], v0=A.ind[j][0];
      const sh=v!=null?v/tot*100:null, sh0=v0!=null?v0/tot0*100:null;
      const dPts=sh!=null&&sh0!=null?sh-sh0:0;
      const usSh=E.us.ind[j][g]!=null?E.us.ind[j][g]/ut*100:null;
      const metric=bubSt.sz==='sh'?(sh||0):(v||0);
      const r=v==null?minR:Math.max(minR,rScale(metric));
      const prev=bubPos&&bubPos[j]?bubPos[j]:null;
      // Deterministic ring seed on first draw so positions stay recognizable
      const ang=(j/E.sect.length)*Math.PI*2 - Math.PI/2;
      return{j,full,shLab:SECT_SH[j]||full,v,v0,sh,sh0,dPts,usSh,r,x:prev?prev.x:W/2+Math.cos(ang)*W*.22,y:prev?prev.y:Hh/2+Math.sin(ang)*Hh*.22};
    });

    // Deterministic synchronous force pack (keeps bubbles close to prior spots so they visibly grow & shrink!)
    const sim=d3.forceSimulation(nodes)
      .force('x',d3.forceX(W/2).strength(.07))
      .force('y',d3.forceY(Hh/2).strength(.11))
      .force('collide',d3.forceCollide(d=>d.r+3.5).iterations(3))
      .stop();
    for(let k=0;k<55;k++){
      sim.tick();
      for(const d of nodes){
        d.x=Math.max(d.r+4,Math.min(W-d.r-4,d.x));
        d.y=Math.max(d.r+4,Math.min(Hh-d.r-4,d.y));
      }
    }
    bubPos=nodes.map(d=>({x:d.x,y:d.y}));

    const lim=5; // +-5 percentage-point share shift since 1997
    const col=d=>{
      if(d.v==null)return css('--grid');
      if(g===0)return d3.interpolateRgb(css('--seq0'),css('--seq1'))(.25+.65*(d.r/maxR));
      return d.dPts>=0
        ?d3.interpolateRgb(css('--mid'),css('--blue'))(Math.sqrt(Math.min(1,d.dPts/lim)))
        :d3.interpolateRgb(css('--mid'),css('--red'))(Math.sqrt(Math.min(1,-d.dPts/lim)));
    };

    const svg=d3.select('#eBub').attr('viewBox',`0 0 ${W} ${Hh}`);
    let grp=svg.select('g.bubs');
    if(grp.empty()){svg.selectAll('*').remove();grp=svg.append('g').attr('class','bubs')}
    // Background year watermark
    let wm=svg.select('text.bwm');
    if(wm.empty())wm=svg.insert('text','g.bubs').attr('class','bwm').attr('x',W-12).attr('y',Hh-12).attr('text-anchor','end').attr('font-size',48).attr('font-weight',800).attr('fill',css('--grid')).style('pointer-events','none').style('font-variant-numeric','tabular-nums');
    wm.attr('x',W-12).attr('y',Hh-12).text(gy);

    const dur=animate?320:0;
    const items=grp.selectAll('g.bub').data(nodes,d=>d.j).join(
      enter=>{
        const eg=enter.append('g').attr('class','bub').style('cursor','pointer').attr('transform',d=>`translate(${d.x},${d.y})`);
        eg.append('circle').attr('r',d=>d.r).attr('stroke',css('--surface')).attr('stroke-width',1.6);
        eg.append('text').attr('class','bl1').attr('text-anchor','middle').attr('font-weight',650).style('pointer-events','none');
        eg.append('text').attr('class','bl2').attr('text-anchor','middle').style('pointer-events','none').style('font-variant-numeric','tabular-nums');
        eg.append('text').attr('class','bl3').attr('text-anchor','middle').style('pointer-events','none').style('font-variant-numeric','tabular-nums');
        return eg;
      }
    );

    items.on('mousemove',(e,d)=>{
      const pctCh=d.v!=null&&d.v0?((d.v/d.v0-1)*100):null;
      showTip(e,`<b>${d.full} (${gy})</b><br>${name}: <b>${d.sh==null?'withheld':d.sh.toFixed(1)+'% of GDP'}</b>${d.v!=null?' · '+big(d.v*1e6):''}`
        +(d.sh0!=null&&g>0?`<br>Share since 1997: <b>${d.dPts>=0?'+':'−'}${Math.abs(d.dPts).toFixed(1)} pts</b> (${d.sh0.toFixed(1)}% → ${d.sh.toFixed(1)}%)`:'')
        +(pctCh!=null&&g>0?`<br>Dollar GDP since 1997: ${pctCh>=0?'+':'−'}${fmt(Math.round(Math.abs(pctCh)))}%`:'')
        +(!isUS&&d.usSh!=null?`<br><span class="m">U.S. share in ${gy}: ${d.usSh.toFixed(1)}%</span>`:''));
      d3.select(e.currentTarget).select('circle').attr('stroke',css('--ink')).attr('stroke-width',2.2);
    }).on('mouseleave',e=>{
      hideTip();
      d3.select(e.currentTarget).select('circle').attr('stroke',css('--surface')).attr('stroke-width',1.6);
    });

    const t=dur?items.transition().duration(dur).ease(d3.easeCubicOut):items;
    t.attr('transform',d=>`translate(${d.x},${d.y})`);
    (dur?items.select('circle').transition().duration(dur).ease(d3.easeCubicOut):items.select('circle'))
      .attr('r',d=>d.r).attr('fill',col);

    items.each(function(d){
      const fill=col(d), ink=d3.hsl(fill).l>.56?'#191919':'#fff', subInk=d3.hsl(fill).l>.56?'rgba(25,25,25,.78)':'rgba(255,255,255,.85)';
      const gEl=d3.select(this), r=d.r;
      const fs1=r>52?13:r>38?11.5:r>27?10:0;
      const showDelta=g>0&&r>42&&d.sh0!=null;
      const showSh=r>23&&d.sh!=null;
      gEl.select('.bl1').attr('fill',ink).attr('font-size',fs1||'10').attr('y',showDelta?-6:showSh?-2:4).text(fs1?d.shLab:'');
      gEl.select('.bl2').attr('fill',ink).attr('font-size',r>44?12:10.5).attr('font-weight',fs1?500:650).attr('y',showDelta?9:fs1?11:4).text(showSh?d.sh.toFixed(1)+'%':'');
      gEl.select('.bl3').attr('fill',subInk).attr('font-size',10.5).attr('y',23).text(showDelta?`${d.dPts>=0?'+':'−'}${Math.abs(d.dPts).toFixed(1)} pts`:'');
    });

    if(g===0)ramp('eBubRamp',[css('--seq0'),css('--seq1')],'Smaller industry (1997 baseline)','Larger industry');
    else ramp('eBubRamp',[css('--red'),css('--mid'),css('--blue')],'Shrinking share (−5 pts vs. 1997)','Growing share (+5 pts vs. 1997)');
    $('eBubNote').textContent=`Press ▶ to watch ${name}’s 14 industries grow and shrink from 1997 to ${E.gy[E.gy.length-1]}. Bubble size shows ${bubSt.sz==='sh'?'each industry’s share of GDP':'dollar GDP (nominal)'}; color shows whether its share of GDP has grown (blue) or shrunk (red) since 1997. Hover any bubble for full details.`;
  }

  /* ==================== 4. COMPARE & FIND TAB (STATES, METROS, CITIES, NEIGHBORHOODS) ==================== */
  let CMP_READY=false, CMP_DATA=null, PL=null, PL_PROM=null, POL=null, POL_PROM=null;
  const cmpSt={clv:'st',a:null,b:null,fa:'top',fb:'top',lv:'st',mcity:'all',mpvi:'all'};
  const fmtPvi=v=>{if(v==null)return'–';if(Math.abs(v)<0.5)return'EVEN';return`${v>0?'R':'D'}+${Math.round(Math.abs(v))}`};
  const fmtMar=v=>v==null?'–':Math.abs(v)<0.05?'EVEN':`${v>0?'R':'D'}+${Math.abs(v).toFixed(1)}%`;
  const pviCol=(v,lim=25)=>v==null?css('--grid'):v>=0?d3.interpolateRgb(css('--mid'),css('--red'))(Math.sqrt(Math.min(1,v/lim))):d3.interpolateRgb(css('--mid'),css('--blue'))(Math.sqrt(Math.min(1,-v/lim)));
  function loadPolData(){
    if(POL)return Promise.resolve(POL);
    if(!POL_PROM)POL_PROM=J('politics.json').then(d=>{d.ix=Object.fromEntries(d.cf.map((f,i)=>[f,i]));POL=d;return d});
    return POL_PROM;
  }
  function loadPlaces(){
    if(PL)return Promise.resolve(PL);
    if(!PL_PROM)PL_PROM=J('places.json').then(d=>{PL=d;buildSearchIndex();return d});
    return PL_PROM;
  }
  function unpackPlace(v,isNb){
    const cityLbl=isNb?PL.nc[v[1]]:null;
    const stAb=isNb?cityLbl.split(', ')[1]:v[1];
    return{
      name:v[0],full:isNb?`${v[0]} (${cityLbl})`:`${v[0]}, ${stAb}`,short:isNb?`${v[0]}, ${cityLbl.split(', ')[0]}`:`${v[0]}, ${stAb}`,
      st:stAb,city:cityLbl,ci:isNb?v[1]:null,mi:v[2],akey:v[3],lon:v[4],lat:v[5],
      pop:v[6],medAge:v[7],ba:v[8]!=null?v[8]/1000:null,grad:v[9]!=null?v[9]/1000:null,medInc:v[10],
      wh:v[11]!=null?v[11]/1000:null,bl:v[12]!=null?v[12]/1000:null,hi:v[13]!=null?v[13]/1000:null,as:v[14]!=null?v[14]/1000:null,
      mar:v[15]!=null?v[15]/1000:null,kids:v[16]!=null?v[16]/1000:null,own:v[17]!=null?v[17]/1000:null,
      val:v[18],rent:v[19],burd:v[20]!=null?v[20]/1000:null,yr:v[21],sfd:v[22]!=null?v[22]/1000:null,nocar:v[23]!=null?v[23]/1000:null,
      eng:v[24]!=null?v[24]/1000:null,spa:v[25]!=null?v[25]/1000:null
    };
  }
  function openPlaceInSoc(lv,mi,akey){
    const target=(curTab==='fam'||curTab==='home')?curTab:'soc';
    showTab(target);
    const go=()=>{if(SO)soGo(lv,'m:'+mi,akey);else setTimeout(go,150)};
    go();
  }
  function ensureAllDatasets(){
    if(CMP_READY)return Promise.resolve(CMP_DATA);
    $('cmpBody').innerHTML='<div class="skel" style="height:260px"></div>';
    $('matCount').textContent='Loading datasets…';
    const reqs=[
      E?Promise.resolve(E):J('econ.json').then(d=>(E=d)),
      RPP?Promise.resolve(RPP):J('rpp.json').then(d=>(RPP=d)),
      IRS?Promise.resolve(IRS):J('irs.json').then(d=>(IRS=d)),
      SO?Promise.resolve(SO):J('social.json').then(d=>(SO=d)),
      SOC?Promise.resolve(SOC):J('social_cty.json').then(d=>{SOC=d;SOC.ix=Object.fromEntries(d.f.map((f,i)=>[f,i]));return d}),
      FA?Promise.resolve(FA):J('family.json').then(d=>(FA=d)),
      HO?Promise.resolve(HO):J('home.json').then(d=>(HO=d)),
      HOC?Promise.resolve(HOC):J('home_cty.json').then(d=>{HOC=d;HOC.ix=Object.fromEntries(d.f.map((f,i)=>[f,i]));return d}),
      CO?Promise.resolve(CO):J('commute.json').then(d=>(CO=d)),
      COC?Promise.resolve(COC):J('commute_cty.json').then(d=>{COC=d;COC.ix=Object.fromEntries(d.f.map((f,i)=>[f,i]));return d}),
      VI?Promise.resolve(VI):J('vices.json').then(d=>(VI=d)),
      loadHealth(true),
      loadPlaces(),
      loadPolData(),
      LM?Promise.resolve(LM):J('labor/metrics.json?v=1').then(d=>(LM=d)).catch(()=>null)
    ];
    return Promise.all(reqs).then(()=>{
      CMP_READY=true;
      CMP_DATA=buildMatcherIndex();
      setupCmp();
      drawGlance();
      drawCmp();
      drawMatcher();
      return CMP_DATA;
    }).catch(err=>{
      console.error(err);
      $('cmpBody').innerHTML='<div class="empty">Some datasets couldn’t be loaded.</div>';
    });
  }

  function stateMetrics(i){
    const f=SFIPS[i];
    const ys=F.yl.slice(-5), n=ys.length;
    let inn=0,out=0;
    for(const y of ys)for(const [c,o,e] of F.years[y].f){if(o<51){if(c===i)inn+=e;if(o===i)out+=e}}
    const pop=popAvg(i,ys), net=(inn-out)/n, rate=pop?net/pop*1000:null;
    const ir=IRS.s[i], ik=IRS.y.length-1;
    const netAgi=ir.in_agi[ik]-ir.out_agi[ik], inAvg=ir.in_n1[ik]?ir.in_agi[ik]/ir.in_n1[ik]:null;
    const ey=2024, ei=E.iy.indexOf(ey), gi=E.gy.indexOf(ey), ri=RPP.y.indexOf(ey);
    const pci=E.s[i].pi[ei]*1e6/E.s[i].pop[ei], rpp=RPP.s[i].all[ri], pcirpp=pci/(rpp/100);
    const gdppc=E.s[i].gdp[gi]*1e6/E.s[i].pop[ei];
    const S=SO.st[f], ed=S.slice(39,45), ba=(ed[4]+ed[5])/d3.sum(ed), medInc=S[61], medAge=S[38], pop24=S[0]+S[1];
    const Fm=FA.st[f], ad=d3.sum(Fm.slice(0,10)), mar=(Fm[1]+Fm[6])/ad;
    const Hm=HO.st[f], ten=Hm[16]+Hm[17], own=Hm[16]/ten, val=Hm[28], rent=Hm[37], rb=d3.sum(Hm.slice(38,42)), burd=(Hm[40]+Hm[41])/rb;
    const Cv=CO.st[f], wfh=Cv[7]/Cv[0], tr=Cv[3]/Cv[0], cmin=Cv[8]/(Cv[0]-Cv[7]);
    const le=HL.le.st[i].T[3], vio=VI.m.c_vio.st[i], od=VI.m.od.st[i], ob=VI.m.b_ob.st[i];
    const mj=VI.law.mj.k[VI.law.mj.st[i]], sb=VI.law.sb.k[VI.law.sb.st[i]];
    const pv=POL?POL.s[i]:null;
    return{i,f,name:F.states[i],pop:pop24,net,rate,netAgi,inAvg,pci,rpp,pcirpp,gdppc,medAge,ba,medInc,mar,own,val,rent,burd,wfh,tr,cmin,le,vio,od,ob,mj,sb,
      pvi:pv?pv[0]:null,m24:pv?pv[1]:null,m20:pv?pv[2]:null,ev24:pv?pv[4]:null,ev30:pv?pv[5]:null};
  }

  const GL=[
    ['People','Transplants','share of residents born in another state',m=>m.tp,p0,1,'people','rkCard'],
    ['People','Keeps its people','share of its natives still living there',m=>m.kp,p0,1,'people','rkCard'],
    ['People','Net migration','people a year per 1,000 residents, moves from other states minus moves to them (last 5 years)',m=>m.rate,v=>(v>=0?'+':'')+v.toFixed(1),1,'moves','mCard'],
    ['People','Net income from moves','income moving in minus moving out, latest tax year',m=>m.netAgi,fmtB,1,'moves','mnCard'],
    ['People','Born abroad','share of residents',m=>m.ab,p0,1,'people','rkCard'],
    ['Money','Income per person, cost-adjusted','personal income ÷ regional price parity, 2024',m=>m.pcirpp,fmtD,1,'econ',null],
    ['Money','Cost of living','regional price parity, U.S. = 100',m=>m.rpp,v=>v.toFixed(1),1,'econ',null],
    ['Money','Median household income','',m=>m.medInc,fmtD,1,'soc',null],
    ['Home','Median rent','',m=>m.rent,fmtD,1,'home',null],
    ['Home','Own their home','share of households',m=>m.own,p0,1,'home',null],
    ['Home','Work from home','share of workers',m=>m.wfh,p0,1,'home',null],
    ['People','Median age','',m=>m.medAge,v=>v.toFixed(1),1,'demo',null],
    ['People','Bachelor’s degree or more','adults 25 and older',m=>m.ba,p0,1,'soc',null],
    ['Health','Life expectancy','years at birth',m=>m.le,v=>v.toFixed(1),1,'health',null],
    ['Health','Violent crime','per 100,000 people',m=>m.vio,v=>fmt(Math.round(v)),1,'vice',null],
    ['Politics','Partisan lean','points more Republican (R) or Democratic (D) than the U.S.',m=>m.pvi,fmtPvi,0,'pol',null]];
  let GLM=null;
  function drawGlance(){
    if(!CMP_READY||!$('glTiles'))return;
    if(!GLM){GLM=d3.range(51).map(i=>stateMetrics(i));const S=typeof rkStats==='function'&&typeof B!=='undefined'&&B?rkStats(Object.keys(B.years).sort().pop()):null;
      if(S)GLM.forEach((m,i)=>{if(S[i])Object.assign(m,{tp:S[i].tp,kp:S[i].kp,ab:S[i].ab,dest:S[i].dest,left:S[i].left})})}
    const sel=$('glSt');if(!sel.options.length){sel.innerHTML=F.states.map((n,i)=>`<option value="${i}">${n}</option>`).join('');sel.onchange=e=>{st.s=+e.target.value;save();all()};
      $('glLink').onclick=()=>{const u=location.origin+location.pathname+`?state=${ABBR[st.s]}#compare`;navigator.clipboard&&navigator.clipboard.writeText(u).then(()=>{$('glLink').textContent='Copied';setTimeout(()=>$('glLink').textContent='Copy link',1500)})}}
    const i=st.s,M=GLM[i];sel.value=i;
    const tiles=GL.map(([grp,lab,sub,f,fm,dir,tab,card])=>{const vs=GLM.map(f).filter(v=>v!=null&&isFinite(v)),v=f(M);if(v==null||!isFinite(v))return'';
      const rank=1+vs.filter(x=>x>v).length,lo=d3.min(vs),hi=d3.max(vs),q=hi>lo?(v-lo)/(hi-lo):.5;
      return`<div class="tile" data-tab="${tab}" data-card="${card||''}" style="cursor:pointer" title="Open ${grp}"><span class="m" style="font-size:11.5px;text-transform:uppercase;letter-spacing:.04em">${grp}</span><b style="font-size:13.5px">${lab}</b><span style="font-size:22px;font-weight:700">${fm(v)}</span>
        <span class="m" style="font-size:12px">${dir===0?(v>0?'#'+rank+' most Republican':'#'+(vs.length+1-rank)+' most Democratic'):'#'+rank+' of '+vs.length}${sub?' · '+sub:''}</span>
        <span style="position:relative;height:6px;border-radius:3px;background:var(--grid);margin-top:4px"><i style="position:absolute;left:calc(${(q*100).toFixed(1)}% - 4px);top:-2px;width:8px;height:10px;border-radius:3px;background:var(--s1)"></i></span></div>`}).join('');
    let dest='';if(M.dest&&M.left){const j=d3.range(51).filter(k=>k!==i).sort((a,b)=>M.dest[b]-M.dest[a])[0];dest=`<div class="tile" data-tab="people" data-card="deCard" style="cursor:pointer"><span class="m" style="font-size:11.5px;text-transform:uppercase;letter-spacing:.04em">People</span><b style="font-size:13.5px">Where its natives go</b><span style="font-size:22px;font-weight:700">${F.states[j]}</span><span class="m" style="font-size:12px">${p0(M.dest[j]/M.left)} of natives living in other states</span></div>`}
    $('glTiles').innerHTML=tiles+dest;
    $('glTiles').onclick=e=>{const t=e.target.closest('.tile');if(!t)return;if(t.dataset.card)openCard($(t.dataset.card));else showTab(t.dataset.tab)};
    const top=GL.map(g=>{const vs=GLM.map(g[3]).filter(v=>v!=null),v=g[3](M);return v==null?null:[g[1],1+vs.filter(x=>x>v).length,vs.length,g[5]]}).filter(x=>x&&x[3]===1);
    const best=top.filter(t=>t[1]<=3),worst=top.filter(t=>t[1]>=t[2]-2);
    $('glH').textContent=`${F.states[i]} at a glance`;
    $('glSub').textContent=`About ${fmt(Math.round(M.pop/1e3)*1e3)} people.${best.length?` Among the top 3 for ${best.map(t=>t[0].toLowerCase()).join(', ')}.`:''}${worst.length?` Among the bottom 3 for ${worst.map(t=>t[0].toLowerCase()).join(', ')}.`:''}`;
  }
  window.drawGlance=drawGlance;
  function metroMetrics(mi){
    const m=E.m[mi], k=E.miy.length-1, g=E.mgy.length-1;
    const kUse=m.pi[k]!=null?k:k-1, gUse=m.gdp[g]!=null?g:g-1;
    const epop=m.pop[kUse], pci=m.pi[kUse]!=null&&epop?m.pi[kUse]*1e6/epop:null;
    const gdp=m.gdp[gUse]!=null?m.gdp[gUse]*1e6:null, gdppc=gdp&&epop?gdp/epop:null;
    const g5=gUse>=5&&m.rgdp[gUse]!=null&&m.rgdp[gUse-5]!=null?(Math.pow(m.rgdp[gUse]/m.rgdp[gUse-5],1/5)-1)*100:null;
    const S=SO.mt[mi], ed=S.slice(39,45), et=d3.sum(ed)||1, rc=S.slice(62,68), rt=d3.sum(rc)||1;
    const Fm=FA.mt[mi], ad=d3.sum(Fm.slice(0,10))||1;
    const Hm=HO.mt[mi], ten=(Hm[16]+Hm[17])||1, rb=d3.sum(Hm.slice(38,42))||1, sp=d3.sum(Hm.slice(0,13))||1, hh=d3.sum(Hm.slice(66,70))||1;
    const Cv=CO.mt[mi];
    return{
      mi,name:m.n,pop:S[0]+S[1],gdp,gdppc,pci,g5,
      medAge:S[38],ba:(ed[4]+ed[5])/et,grad:ed[5]/et,medInc:S[61],
      wh:rc[0]/rt,bl:rc[1]/rt,hi:rc[2]/rt,as:rc[3]/rt,
      mar:(Fm[1]+Fm[6])/ad,kids:Fm[10]?Fm[11]/Fm[10]:null,
      own:Hm[16]/ten,val:Hm[28],rent:Hm[37],burd:(Hm[40]+Hm[41])/rb,nocar:Hm[66]/hh,eng:Hm[0]/sp,spa:Hm[1]/sp,
      wfh:Cv&&Cv[0]?Cv[7]/Cv[0]:null,tr:Cv&&Cv[0]?Cv[3]/Cv[0]:null,cmin:Cv&&Cv[0]>Cv[7]?Cv[8]/(Cv[0]-Cv[7]):null,
      ...laborMetrics(mi)
    };
  }

  function laborMetrics(mi){
    const L=LM&&LM.m[mi];if(!L)return{};
    const way=L.cur[0].map((v,i)=>v+L.cur[2][i]),am=d3.maxIndex(way.slice(0,72));
    return{jobs:L.jobs,pay3:L.pay3,dt5:L.dt5,cf:L.cf,earn:L.earn,rpp:L.rpp,earnAdj:L.earnAdj,peak:am*10,lon:L.o[0],lat:L.o[1],gain:L.gain,commuters:L.c};
  }
  function buildMatcherIndex(){
    const states=d3.range(51).map(stateMetrics);
    const metros=E.m.map((_,i)=>metroMetrics(i));
    const counties=[];
    if(H&&H.paths&&SOC&&HOC&&COC){
      for(const p of H.paths){
        const f=p.id, si=SOC.ix[f], hi=HOC.ix[f], ci=COC.ix[f];
        if(si==null||hi==null||ci==null)continue;
        const S=SOC.s[si], Hm=HOC.s[hi], C=COC.s[ci];
        if(!S||!Hm||!C||!C[0])continue;
        const pop=S[0]+S[1], ed=S.slice(39,45), et=d3.sum(ed)||1, ba=(ed[4]+ed[5])/et;
        const medInc=S[61], val=Hm[28], rent=Hm[37], wfh=C[3]/C[0], cmin=C[4]!=null?C[4]/10:null;
        if(medInc==null||val==null||rent==null||cmin==null)continue;
        const pi=POL?POL.ix[f]:null, pv=pi!=null?POL.c[pi]:null;
        counties.push({id:f,name:`${p.name}, ${sAb(f)}`,pop,medInc,ba,val,rent,wfh,cmin,pvi:pv?pv[0]:null,m24:pv?pv[1]:null});
      }
    }
    const cities=PL?PL.c.map((v,idx)=>({...unpackPlace(v,false),idx})):[];
    const nbs=PL?PL.n.map((v,idx)=>({...unpackPlace(v,true),idx})):[];
    return{states,metros,counties,cities,nbs};
  }

  function cmpPopulatePickers(keepSelection){
    const lv=cmpSt.clv;
    for(const b of $('cmpLv').children)b.setAttribute('aria-pressed',b.dataset.v===lv);
    $('cmpFAW').hidden=lv==='st'||lv==='mt';
    $('cmpFBW').hidden=lv==='st'||lv==='mt';

    if(lv==='st'){
      $('cmpAL').textContent='State A';$('cmpBL').textContent='State B';
      const opts=F.states.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
      $('cmpA').innerHTML=opts;$('cmpB').innerHTML=opts;
      if(!keepSelection||cmpSt.a==null||cmpSt.a>=51){cmpSt.a=st.s;cmpSt.b=st.s===43?4:43}
      $('cmpA').value=cmpSt.a;$('cmpB').value=cmpSt.b;
      $('cmpPresets').innerHTML=[['CA','TX','California vs. Texas'],['NY','FL','New York vs. Florida'],['WA','CO','Washington vs. Colorado'],['IL','TN','Illinois vs. Tennessee'],['MA','NC','Massachusetts vs. North Carolina']]
        .map(([a,b,l])=>`<button class="mchip" data-a="${ABBR.indexOf(a)}" data-b="${ABBR.indexOf(b)}">${l}</button>`).join('');
    } else if(lv==='mt'){
      $('cmpAL').textContent='Metro A';$('cmpBL').textContent='Metro B';
      const sorted=CMP_DATA.metros.map((m,i)=>[m.name,i]).sort((a,b)=>a[0].localeCompare(b[0]));
      const opts=sorted.map(([n,i])=>`<option value="${i}">${n}</option>`).join('');
      $('cmpA').innerHTML=opts;$('cmpB').innerHTML=opts;
      const findM=p=>CMP_DATA.metros.findIndex(m=>m.name.startsWith(p));
      if(!keepSelection||cmpSt.a==null||cmpSt.a>=CMP_DATA.metros.length){cmpSt.a=findM('New York');cmpSt.b=findM('Los Angeles')}
      $('cmpA').value=cmpSt.a;$('cmpB').value=cmpSt.b;
      $('cmpPresets').innerHTML=[['New York','Los Angeles','New York vs. Los Angeles'],['San Francisco','Austin','San Francisco vs. Austin'],['Seattle','Denver','Seattle vs. Denver'],['Miami','Chicago','Miami vs. Chicago'],['Boston','Dallas','Boston vs. Dallas']]
        .map(([a,b,l])=>`<button class="mchip" data-a="${findM(a)}" data-b="${findM(b)}">${l}</button>`).join('');
    } else if(lv==='city'){
      $('cmpFAL').textContent='State filter A';$('cmpFBL').textContent='State filter B';
      $('cmpAL').textContent='City A';$('cmpBL').textContent='City B';
      const stOpts='<option value="top">Top 200 U.S. cities</option>'+F.states.map((n,i)=>`<option value="${ABBR[i]}">${n}</option>`).join('');
      $('cmpFA').innerHTML=stOpts;$('cmpFB').innerHTML=stOpts;
      if(!keepSelection){cmpSt.fa='top';cmpSt.fb='top'}
      $('cmpFA').value=cmpSt.fa;$('cmpFB').value=cmpSt.fb;
      const fillC=(selId,filt,curIdx)=>{
        const list=filt==='top'?CMP_DATA.cities.slice(0,200):CMP_DATA.cities.filter(c=>c.st===filt).sort((a,b)=>a.name.localeCompare(b.name));
        $(selId).innerHTML=list.map(c=>`<option value="${c.idx}">${c.name}, ${c.st} (${fmt(c.pop)})</option>`).join('');
        const chosen=list.some(c=>c.idx===curIdx)?curIdx:(list[0]?list[0].idx:0);
        $(selId).value=chosen;return chosen;
      };
      const findC=(nm,stA)=>CMP_DATA.cities.findIndex(c=>c.name===nm&&c.st===stA);
      if(!keepSelection){cmpSt.a=findC('San Francisco','CA');cmpSt.b=findC('Austin','TX')}
      cmpSt.a=fillC('cmpA',cmpSt.fa,cmpSt.a);
      cmpSt.b=fillC('cmpB',cmpSt.fb,cmpSt.b);
      $('cmpPresets').innerHTML=[['New York','NY','Los Angeles','CA','New York vs. Los Angeles'],['San Francisco','CA','Austin','TX','San Francisco vs. Austin'],['Chicago','IL','Houston','TX','Chicago vs. Houston'],['Seattle','WA','Denver','CO','Seattle vs. Denver'],['Miami','FL','Boston','MA','Miami vs. Boston']]
        .map(([na,sa,nb,sb,l])=>`<button class="mchip" data-a="${findC(na,sa)}" data-b="${findC(nb,sb)}" data-fa="top" data-fb="top">${l}</button>`).join('');
    } else {
      $('cmpFAL').textContent='City A';$('cmpFBL').textContent='City B';
      $('cmpAL').textContent='Neighborhood A';$('cmpBL').textContent='Neighborhood B';
      const cOpts=PL.nc.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
      $('cmpFA').innerHTML=cOpts;$('cmpFB').innerHTML=cOpts;
      const findNb=(nm,cityPrefix)=>CMP_DATA.nbs.findIndex(x=>x.name===nm&&x.city.startsWith(cityPrefix));
      const fillN=(selId,ci,curIdx)=>{
        const list=CMP_DATA.nbs.filter(x=>x.ci===+ci);
        $(selId).innerHTML=list.map(x=>`<option value="${x.idx}">${x.name} (${fmt(x.pop)})</option>`).join('');
        const chosen=list.some(x=>x.idx===curIdx)?curIdx:(list[0]?list[0].idx:0);
        $(selId).value=chosen;return chosen;
      };
      if(!keepSelection){
        const ia=findNb('Park Slope','New York'), ib=findNb('Lincoln Park','Chicago');
        cmpSt.a=ia>=0?ia:0; cmpSt.b=ib>=0?ib:1;
        cmpSt.fa=String(CMP_DATA.nbs[cmpSt.a].ci); cmpSt.fb=String(CMP_DATA.nbs[cmpSt.b].ci);
      }
      $('cmpFA').value=cmpSt.fa;$('cmpFB').value=cmpSt.fb;
      cmpSt.a=fillN('cmpA',cmpSt.fa,cmpSt.a);
      cmpSt.b=fillN('cmpB',cmpSt.fb,cmpSt.b);
      const presets=[['Park Slope','New York','Lincoln Park','Chicago','Park Slope (NYC) vs. Lincoln Park (Chicago)'],
        ['Greenpoint','New York','Mission','San Francisco','Greenpoint (NYC) vs. Mission (SF)'],
        ['Upper East Side-Carnegie Hill','New York','Pacific Heights','San Francisco','Upper East Side (NYC) vs. Pacific Heights (SF)'],
        ['Venice','Los Angeles','Ballard','Seattle','Venice (LA) vs. Ballard (Seattle)'],
        ['Back Bay','Boston','South Boston','Boston','Back Bay vs. South Boston']];
      $('cmpPresets').innerHTML=presets.map(([na,ca,nb,cb,l])=>{
        const ia=findNb(na,ca), ib=findNb(nb,cb);
        if(ia<0||ib<0)return'';
        return`<button class="mchip" data-a="${ia}" data-b="${ib}" data-fa="${CMP_DATA.nbs[ia].ci}" data-fb="${CMP_DATA.nbs[ib].ci}">${l}</button>`;
      }).join('');
    }
  }

  function setupCmp(){
    if($('cmpA')._wired)return;
    $('cmpA')._wired=true;
    $('cmpLv').onclick=e=>{const b=e.target.closest('button');if(!b)return;cmpSt.clv=b.dataset.v;cmpPopulatePickers(false);drawCmp()};
    $('cmpFA').onchange=e=>{cmpSt.fa=e.target.value;cmpPopulatePickers(true);drawCmp()};
    $('cmpFB').onchange=e=>{cmpSt.fb=e.target.value;cmpPopulatePickers(true);drawCmp()};
    $('cmpA').onchange=e=>{cmpSt.a=+e.target.value;drawCmp()};
    $('cmpB').onchange=e=>{cmpSt.b=+e.target.value;drawCmp()};
    $('cmpSwap').onclick=()=>{
      const t=cmpSt.a;cmpSt.a=cmpSt.b;cmpSt.b=t;
      const tf=cmpSt.fa;cmpSt.fa=cmpSt.fb;cmpSt.fb=tf;
      cmpPopulatePickers(true);drawCmp();
    };
    $('cmpPresets').onclick=e=>{
      const b=e.target.closest('button');if(!b)return;
      if(b.dataset.fa!=null)cmpSt.fa=b.dataset.fa;
      if(b.dataset.fb!=null)cmpSt.fb=b.dataset.fb;
      cmpSt.a=+b.dataset.a;cmpSt.b=+b.dataset.b;
      cmpPopulatePickers(true);drawCmp();
    };
    cmpPopulatePickers(false);

    // Matcher controls
    $('matLv').onclick=e=>{const b=e.target.closest('button');if(!b)return;cmpSt.lv=b.dataset.v;cmpSt.mpvi='all';if($('matPvi'))$('matPvi').value='all';resetMatcherFilters();drawMatcher()};
    $('matReset').onclick=()=>{cmpSt.mpvi='all';if($('matPvi'))$('matPvi').value='all';resetMatcherFilters();drawMatcher()};
    $('matCity').innerHTML='<option value="all">All 19 cities</option>'+PL.nc.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
    $('matCity').onchange=e=>{cmpSt.mcity=e.target.value;drawMatcher()};
    if($('matPvi'))$('matPvi').onchange=e=>{cmpSt.mpvi=e.target.value;drawMatcher()};
    const setCnt=(v,l)=>{const b=$('matLv').querySelector(`[data-v="${v}"]`);if(b)b.textContent=l};
    setCnt('cty',`Counties (${fmt(CMP_DATA.counties.length)})`);
    setCnt('city',`Cities (${fmt(CMP_DATA.cities.length)})`);
    setCnt('nb',`Neighborhoods (${fmt(CMP_DATA.nbs.length)})`);
    buildMatcherSliders();
  }

  function renderCmpTable(nameA,nameB,rows,linkA,linkB){
    $('cmpBody').innerHTML=`<table><thead><tr><th>Measure</th><th class="n" style="color:var(--s1)">${nameA}${linkA?` <a href="#social" data-open="a" style="font-weight:400;font-size:12px">↗</a>`:''}</th><th class="n" style="color:var(--s2)">${nameB}${linkB?` <a href="#social" data-open="b" style="font-weight:400;font-size:12px">↗</a>`:''}</th><th class="n">Difference</th></tr></thead><tbody>`+
      rows.map(r=>{
        if(r.length===1)return`<tr><td colspan="4" class="cmp-sec">${r[0]}</td></tr>`;
        const [lab,va,vb,f,dir,df]=r;
        const isNum=typeof va==='number'&&typeof vb==='number';
        const aWin=isNum&&dir!==0&&((dir>0&&va>vb)||(dir<0&&va<vb));
        const bWin=isNum&&dir!==0&&((dir>0&&vb>va)||(dir<0&&vb<va));
        const diff=isNum&&df?(Math.abs(va-vb)<1e-6?'Tie':df(va-vb)):'';
        return`<tr><td>${lab}</td><td class="n${aWin?' cmp-win':''}">${va==null?'–':f(va)}</td><td class="n${bWin?' cmp-win':''}">${vb==null?'–':f(vb)}</td><td class="n" style="color:var(--mute)">${diff}</td></tr>`;
      }).join('')+'</tbody></table>';
    for(const a of $('cmpBody').querySelectorAll('a[data-open]'))a.onclick=e=>{e.preventDefault();(a.dataset.open==='a'?linkA:linkB)()};
  }

  function drawCmp(){
    if(!CMP_READY)return;
    const dUsd=d=>(d>0?'+':'−')+'$'+fmt(Math.round(Math.abs(d)));
    const dK=d=>(d>0?'+':'−')+'$'+fmt(Math.round(Math.abs(d)/1000))+'k';
    const dK0=d=>(d>0?'+':'−')+'$'+Math.round(Math.abs(d))+'k';
    const dPts=d=>(d>0?'+':'−')+(Math.abs(d)*100).toFixed(1)+' pts';
    const d1=d=>(d>0?'+':'−')+Math.abs(d).toFixed(1);
    const dInt=d=>(d>0?'+':'−')+fmt(Math.round(Math.abs(d)));
    const fVal=v=>v>=1e6?'$'+(v/1e6).toFixed(2)+'M':'$'+fmt(Math.round(v/1000))+'k';

    if(cmpSt.clv==='st'){
      const A=CMP_DATA.states[cmpSt.a], B=CMP_DATA.states[cmpSt.b];
      renderCmpTable(A.name,B.name,[
        ['Migration & income flow'],
        ['Net domestic moves / yr (2019–24)',A.net,B.net,v=>(v>=0?'+':'−')+fmt(Math.round(Math.abs(v))),1,dInt],
        ['Net domestic moves per 1,000 residents',A.rate,B.rate,v=>(v>=0?'+':'−')+Math.abs(v).toFixed(1),1,d1],
        ['Net income gained from moves (IRS, 2023–24)',A.netAgi,B.netAgi,fmtB,1,fmtB],
        ['Average income of people moving in (per return)',A.inAvg,B.inAvg,fmtK,0,dK0],
        ['Economy & cost of living (2024)'],
        ['Personal income per person',A.pci,B.pci,fmtD,1,dUsd],
        ['Cost of living index (BEA RPP, U.S. = 100)',A.rpp,B.rpp,v=>v.toFixed(1),-1,d1],
        ['Income adjusted for cost of living',A.pcirpp,B.pcirpp,fmtD,1,dUsd],
        ['GDP per person',A.gdppc,B.gdppc,fmtD,1,dUsd],
        ['People, education & family (ACS 2020–24)'],
        ['Population',A.pop,B.pop,fmt,0,dInt],
        ['Median age',A.medAge,B.medAge,v=>v.toFixed(1)+' yrs',0,d1],
        ['Bachelor’s degree or higher (25+)',A.ba,B.ba,p1x,1,dPts],
        ['Median household income',A.medInc,B.medInc,fmtD,1,dUsd],
        ['Adults 15+ married',A.mar,B.mar,p1x,0,dPts],
        ['Housing & commuting (ACS 2020–24)'],
        ['Homeownership rate',A.own,B.own,p1x,0,dPts],
        ['Median home value',A.val,B.val,fVal,-1,dK],
        ['Median monthly rent (with utilities)',A.rent,B.rent,fmtD,-1,dUsd],
        ['Renters paying 30%+ of income',A.burd,B.burd,p1x,-1,dPts],
        ['Worked from home',A.wfh,B.wfh,p1x,0,dPts],
        ['Public transit to work',A.tr,B.tr,p1x,0,dPts],
        ['Mean one-way commute',A.cmin,B.cmin,v=>v.toFixed(1)+' min',-1,d1],
        ['Health & safety'],
        ['Life expectancy at birth (2021)',A.le,B.le,v=>v.toFixed(1)+' yrs',1,d1],
        ['Violent crime rate (per 100k, 2019)',A.vio,B.vio,v=>fmt(Math.round(v)),-1,dInt],
        ['Overdose death rate (per 100k, 2025)',A.od,B.od,v=>v.toFixed(1),-1,d1],
        ['Adult obesity rate (2024)',A.ob,B.ob,p1x,-1,dPts],
        ['Marijuana law (mid-2026)',A.mj,B.mj,v=>v,0,null],
        ['Sports betting law (mid-2026)',A.sb,B.sb,v=>v,0,null],
        ['Politics & Electoral College (2020–2024)'],
        ['Lean compared with the U.S. (PVI)',A.pvi,B.pvi,fmtPvi,0,d=>(d>0?'R+':'D+')+Math.abs(d).toFixed(1)+' pts'],
        ['2024 Presidential margin',A.m24,B.m24,fmtMar,0,d=>(d>0?'R+':'D+')+Math.abs(d).toFixed(1)+' pts'],
        ['2020 → 2024 presidential shift',A.m24!=null&&A.m20!=null?A.m24-A.m20:null,B.m24!=null&&B.m20!=null?B.m24-B.m20:null,v=>(v>=0?'R+':'D+')+Math.abs(v).toFixed(1)+' pts',0,d1],
        ['Electoral Votes (2024 → 2030 est.)',A.ev24!=null?`${A.ev24} → ${A.ev30} (${A.ev30-A.ev24>=0?'+':'−'}${Math.abs(A.ev30-A.ev24)})`:'–',B.ev24!=null?`${B.ev24} → ${B.ev30} (${B.ev30-B.ev24>=0?'+':'−'}${Math.abs(B.ev30-B.ev24)})`:'–',v=>v,0,null]
      ]);
    } else if(cmpSt.clv==='mt'){
      const A=CMP_DATA.metros[cmpSt.a], B=CMP_DATA.metros[cmpSt.b];
      renderCmpTable(A.name,B.name,[
        ['Economy (BEA, latest year)'],
        ['Metro GDP',A.gdp,B.gdp,big,1,d=>big(Math.abs(d)).replace(/^\$/,(d>0?'+':'−')+'$')],
        ['GDP per person',A.gdppc,B.gdppc,fmtD,1,dUsd],
        ['Personal income per person',A.pci,B.pci,fmtD,1,dUsd],
        ['Real GDP growth (5-yr annual avg)',A.g5,B.g5,v=>(v>=0?'+':'−')+Math.abs(v).toFixed(1)+'%',1,d1],
        ['People, education & demographics (ACS 2020–24)'],
        ['Population',A.pop,B.pop,fmt,0,dInt],
        ['Median age',A.medAge,B.medAge,v=>v.toFixed(1)+' yrs',0,d1],
        ['Bachelor’s degree or higher (25+)',A.ba,B.ba,p1x,1,dPts],
        ['Graduate degree (25+)',A.grad,B.grad,p1x,1,dPts],
        ['Median household income',A.medInc,B.medInc,fmtD,1,dUsd],
        ['White (non-Hispanic)',A.wh,B.wh,p1x,0,dPts],
        ['Hispanic or Latino',A.hi,B.hi,p1x,0,dPts],
        ['Black (non-Hispanic)',A.bl,B.bl,p1x,0,dPts],
        ['Asian or Pacific Islander',A.as,B.as,p1x,0,dPts],
        ['Family, housing & commuting (ACS 2020–24)'],
        ['Adults 15+ married',A.mar,B.mar,p1x,0,dPts],
        ['Households with children under 18',A.kids,B.kids,p1x,0,dPts],
        ['Homeownership rate',A.own,B.own,p1x,0,dPts],
        ['Median home value',A.val,B.val,fVal,-1,dK],
        ['Median monthly rent (with utilities)',A.rent,B.rent,fmtD,-1,dUsd],
        ['Renters paying 30%+ of income',A.burd,B.burd,p1x,-1,dPts],
        ['Households with no car',A.nocar,B.nocar,p1x,0,dPts],
        ['Worked from home',A.wfh,B.wfh,p1x,0,dPts],
        ['Public transit to work',A.tr,B.tr,p1x,0,dPts],
        ['Mean one-way commute',A.cmin,B.cmin,v=>v.toFixed(1)+' min',-1,d1],
        ['Labor (Census job records 2024, ACS 2020–24, BEA 2024)'],
        ['Jobs based here (primary jobs)',A.jobs,B.jobs,fmt,0,dInt],
        ['Jobs paying over $3,333 a month',A.pay3,B.pay3,p1x,1,dPts],
        ['Median earnings (workers)',A.earn,B.earn,fmtD,1,dUsd],
        ['Cost of living (BEA RPP, U.S. = 100)',A.rpp,B.rpp,v=>v.toFixed(1),-1,d1],
        ['Median earnings adjusted for cost of living',A.earnAdj,B.earnAdj,fmtD,1,dUsd],
        ['Jobs within 5 km of downtown',A.dt5,B.dt5,p1x,0,dPts],
        ['Car-free commuters (transit, bike, walk)',A.cf,B.cf,p1x,0,dPts],
        ['Morning rush peaks at',A.peak,B.peak,v=>clk(v),0,null]
      ],()=>openPlaceInSoc('city',A.mi,''),()=>openPlaceInSoc('city',B.mi,''));
    } else {
      const isNb=cmpSt.clv==='nb';
      const list=isNb?CMP_DATA.nbs:CMP_DATA.cities;
      const A=list[cmpSt.a], B=list[cmpSt.b];
      if(!A||!B)return;
      const lv=isNb?'nb':'city';
      renderCmpTable(A.short,B.short,[
        ['People & education (ACS 2020–24)'],
        ['Population',A.pop,B.pop,fmt,0,dInt],
        ['Median age',A.medAge,B.medAge,v=>v.toFixed(1)+' yrs',0,d1],
        ['Bachelor’s degree or higher (25+)',A.ba,B.ba,p1x,1,dPts],
        ['Graduate degree (25+)',A.grad,B.grad,p1x,1,dPts],
        ['Median household income',A.medInc,B.medInc,fmtD,1,dUsd],
        ['Race & Hispanic origin'],
        ['White (non-Hispanic)',A.wh,B.wh,p1x,0,dPts],
        ['Hispanic or Latino',A.hi,B.hi,p1x,0,dPts],
        ['Black (non-Hispanic)',A.bl,B.bl,p1x,0,dPts],
        ['Asian or Pacific Islander',A.as,B.as,p1x,0,dPts],
        ['Family & language'],
        ['Adults 15+ married',A.mar,B.mar,p1x,0,dPts],
        ['Households with children under 18',A.kids,B.kids,p1x,0,dPts],
        ['Speak only English at home',A.eng,B.eng,p1x,0,dPts],
        ['Speak Spanish at home',A.spa,B.spa,p1x,0,dPts],
        ['Housing & cars'],
        ['Homeownership rate',A.own,B.own,p1x,0,dPts],
        ['Median home value',A.val,B.val,fVal,-1,dK],
        ['Median monthly rent (with utilities)',A.rent,B.rent,fmtD,-1,dUsd],
        ['Renters paying 30%+ of income',A.burd,B.burd,p1x,-1,dPts],
        ['Median year built',A.yr,B.yr,v=>String(v),0,dInt],
        ['Detached single-family houses',A.sfd,B.sfd,p1x,0,dPts],
        ['Households with no car',A.nocar,B.nocar,p1x,0,dPts]
      ],()=>openPlaceInSoc(lv,A.mi,A.akey),()=>openPlaceInSoc(lv,B.mi,B.akey));
    }
  }

  /* ---- Find Your State, County, City, or Neighborhood Matcher ---- */
  const ST_FILTERS=[
    {k:'rpp',l:'Max cost of living (U.S. = 100)',min:85,max:116,step:1,def:116,cmp:'le',f:v=>v>=116?'Any':v.toFixed(0)},
    {k:'pcirpp',l:'Min cost-adjusted income',min:55000,max:90000,step:1000,def:55000,cmp:'ge',f:v=>v<=55000?'Any':fmtD(v)},
    {k:'rent',l:'Max median rent',min:900,max:2300,step:50,def:2300,cmp:'le',f:v=>v>=2300?'Any':fmtD(v)},
    {k:'ba',l:'Min bachelor’s degree %',min:20,max:55,step:1,def:20,cmp:'ge',f:v=>v<=20?'Any':v+'%',scale:100},
    {k:'le',l:'Min life expectancy (yrs)',min:70,max:80,step:.5,def:70,cmp:'ge',f:v=>v<=70?'Any':v.toFixed(1)+' yrs'},
    {k:'vio',l:'Max violent crimes per 100,000',min:150,max:1000,step:25,def:1000,cmp:'le',f:v=>v>=1000?'Any':'≤'+v},
    {k:'wfh',l:'Min remote work %',min:5,max:25,step:1,def:5,cmp:'ge',f:v=>v<=5?'Any':v+'%',scale:100},
    {k:'rate',l:'Min net moves in per 1,000',min:-12,max:12,step:1,def:-12,cmp:'ge',f:v=>v<=-12?'Any':(v>=0?'+':'')+v}
  ];
  const CTY_FILTERS=[
    {k:'val',l:'Max median home value',min:150000,max:1200000,step:25000,def:1200000,cmp:'le',f:v=>v>=1200000?'Any':'$'+(v/1000)+'k'},
    {k:'rent',l:'Max median rent',min:700,max:2800,step:50,def:2800,cmp:'le',f:v=>v>=2800?'Any':fmtD(v)},
    {k:'medInc',l:'Min median household income',min:35000,max:130000,step:2500,def:35000,cmp:'ge',f:v=>v<=35000?'Any':'$'+(v/1000)+'k'},
    {k:'ba',l:'Min bachelor’s degree %',min:10,max:65,step:2,def:10,cmp:'ge',f:v=>v<=10?'Any':v+'%',scale:100},
    {k:'wfh',l:'Min remote work %',min:0,max:30,step:1,def:0,cmp:'ge',f:v=>v<=0?'Any':v+'%',scale:100},
    {k:'cmin',l:'Max mean commute (min)',min:15,max:45,step:1,def:45,cmp:'le',f:v=>v>=45?'Any':v+' min'},
    {k:'pop',l:'Min county population',min:0,max:500000,step:10000,def:0,cmp:'ge',f:v=>v<=0?'Any':fmt(v)+'+'}
  ];
  const CITY_FILTERS=[
    {k:'val',l:'Max median home value',min:150000,max:1500000,step:25000,def:1500000,cmp:'le',f:v=>v>=1500000?'Any':'$'+(v/1000)+'k'},
    {k:'rent',l:'Max median rent',min:800,max:3200,step:50,def:3200,cmp:'le',f:v=>v>=3200?'Any':fmtD(v)},
    {k:'medInc',l:'Min median household income',min:35000,max:160000,step:5000,def:35000,cmp:'ge',f:v=>v<=35000?'Any':'$'+(v/1000)+'k'},
    {k:'ba',l:'Min bachelor’s degree %',min:10,max:75,step:2,def:10,cmp:'ge',f:v=>v<=10?'Any':v+'%',scale:100},
    {k:'medAge',l:'Max median age',min:25,max:55,step:1,def:55,cmp:'le',f:v=>v>=55?'Any':'≤'+v+' yrs'},
    {k:'nocar',l:'Min no-car households %',min:0,max:45,step:2,def:0,cmp:'ge',f:v=>v<=0?'Any':v+'%',scale:100},
    {k:'pop',l:'Min city population',min:10000,max:500000,step:10000,def:10000,cmp:'ge',f:v=>v<=10000?'Any':fmt(v)+'+'}
  ];
  const NB_FILTERS=[
    {k:'val',l:'Max median home value',min:150000,max:1800000,step:25000,def:1800000,cmp:'le',f:v=>v>=1800000?'Any':'$'+(v/1000)+'k'},
    {k:'rent',l:'Max median rent',min:800,max:3500,step:50,def:3500,cmp:'le',f:v=>v>=3500?'Any':fmtD(v)},
    {k:'medInc',l:'Min median household income',min:30000,max:180000,step:5000,def:30000,cmp:'ge',f:v=>v<=30000?'Any':'$'+(v/1000)+'k'},
    {k:'ba',l:'Min bachelor’s degree %',min:10,max:80,step:2,def:10,cmp:'ge',f:v=>v<=10?'Any':v+'%',scale:100},
    {k:'medAge',l:'Max median age',min:25,max:55,step:1,def:55,cmp:'le',f:v=>v>=55?'Any':'≤'+v+' yrs'},
    {k:'own',l:'Min homeowners %',min:0,max:80,step:5,def:0,cmp:'ge',f:v=>v<=0?'Any':v+'%',scale:100},
    {k:'nocar',l:'Min no-car households %',min:0,max:70,step:5,def:0,cmp:'ge',f:v=>v<=0?'Any':v+'%',scale:100}
  ];
  let matVals={};
  const clk=m=>{const h=Math.floor(m/60)%24,mm=m%60;return`${(h+11)%12+1}:${String(mm).padStart(2,'0')} ${h<12?'AM':'PM'}`};
  const MT_FILTERS=[
    {k:'earnAdj',l:'Min earnings adjusted for cost of living',min:35000,max:60000,step:1000,def:35000,cmp:'ge',f:v=>v<=35000?'Any':'$'+(v/1000)+'k'},
    {k:'rpp',l:'Max cost of living (U.S. = 100)',min:85,max:120,step:1,def:120,cmp:'le',f:v=>v>=120?'Any':String(v)},
    {k:'wfh',l:'Min working from home %',min:5,max:30,step:1,def:5,cmp:'ge',f:v=>v<=5?'Any':v+'%',scale:100},
    {k:'cf',l:'Min car-free commuters %',min:0,max:20,step:1,def:0,cmp:'ge',f:v=>v<=0?'Any':v+'%',scale:100},
    {k:'pay3',l:'Min jobs paying over $3,333/month %',min:50,max:80,step:1,def:50,cmp:'ge',f:v=>v<=50?'Any':v+'%',scale:100},
    {k:'peak',l:'Morning rush peaks no later than',min:420,max:510,step:10,def:510,cmp:'le',f:v=>v>=510?'Any':clk(v)},
    {k:'cmin',l:'Max mean commute (min)',min:20,max:40,step:1,def:40,cmp:'le',f:v=>v>=40?'Any':v+' min'}
  ];
  function curFilters(){return cmpSt.lv==='mt'?MT_FILTERS:cmpSt.lv==='st'?ST_FILTERS:cmpSt.lv==='cty'?CTY_FILTERS:cmpSt.lv==='city'?CITY_FILTERS:NB_FILTERS}
  function resetMatcherFilters(){
    matVals={};
    for(const fl of curFilters())matVals[fl.k]=fl.def;
    buildMatcherSliders();
  }
  function buildMatcherSliders(){
    for(const b of $('matLv').children)b.setAttribute('aria-pressed',b.dataset.v===cmpSt.lv);
    $('matCityW').hidden=cmpSt.lv!=='nb';
    if($('matPviW'))$('matPviW').hidden=cmpSt.lv!=='st'&&cmpSt.lv!=='cty';
    const fs=curFilters();
    for(const fl of fs)if(matVals[fl.k]==null)matVals[fl.k]=fl.def;
    $('matSliders').innerHTML=fs.map(fl=>`<div class="mctl"><div class="mh"><span>${fl.l}</span><b id="mv_${fl.k}">${fl.f(matVals[fl.k])}</b></div><input type="range" id="mr_${fl.k}" min="${fl.min}" max="${fl.max}" step="${fl.step}" value="${matVals[fl.k]}"></div>`).join('');
    for(const fl of fs){
      $('mr_'+fl.k).oninput=e=>{matVals[fl.k]=+e.target.value;$('mv_'+fl.k).textContent=fl.f(matVals[fl.k]);drawMatcher()};
    }
  }
  function drawMatcher(){
    if(!CMP_READY)return;
    const fs=curFilters(), lv=cmpSt.lv;
    let list=lv==='mt'?CMP_DATA.metros:lv==='st'?CMP_DATA.states:lv==='cty'?CMP_DATA.counties:lv==='city'?CMP_DATA.cities:CMP_DATA.nbs;
    if(lv==='nb'&&cmpSt.mcity!=='all')list=list.filter(x=>x.ci===+cmpSt.mcity);
    const pviOk=x=>{
      const pm=cmpSt.mpvi;
      if(pm==='all'||(lv!=='st'&&lv!=='cty'))return true;
      if(x.pvi==null)return false;
      const rp=Math.round(x.pvi);
      if(pm==='sd')return rp<=-10;
      if(pm==='ld')return rp>-10&&rp<=-2;
      if(pm==='sw')return Math.abs(rp)<=2;
      if(pm==='lr')return rp>=2&&rp<10;
      if(pm==='sr')return rp>=10;
      return true;
    };
    const pass=x=>pviOk(x)&&fs.every(fl=>{
      const t=matVals[fl.k];
      if((fl.cmp==='le'&&t>=fl.max)||(fl.cmp==='ge'&&t<=fl.min))return true;
      const v=x[fl.k];
      if(v==null)return false;
      const val=fl.scale?v*fl.scale:v;
      return fl.cmp==='le'?val<=t:val>=t;
    });
    const matched=list.filter(pass);
    const unit=lv==='mt'?'metro areas':lv==='st'?'states':lv==='cty'?'counties':lv==='city'?'cities':'neighborhoods';
    $('matCount').textContent=`${fmt(matched.length)} of ${fmt(list.length)} ${unit} match`;
    $('matRamp').innerHTML=`<span><span class="sw" style="background:${css('--s1')}"></span>Matches all filters (${fmt(matched.length)})</span><span><span class="sw" style="background:${css('--grid')};outline:1px solid var(--axis)"></span>Outside filters</span>`;

    if(lv==='st'){
      const set=new Set(matched.map(x=>x.i));
      mapSvg('matMap',i=>set.has(i)?css('--s1'):css('--grid'),i=>{const x=CMP_DATA.states[i];return`<b>${x.name}</b> ${set.has(i)?'✓':'·'} <span class="m">PVI ${fmtPvi(x.pvi)}</span><br>Cost of living: ${x.rpp.toFixed(1)} (U.S. = 100) · Cost-adjusted income: ${fmtD(x.pcirpp)}<br>Rent: ${fmtD(x.rent)} · Bachelor’s degree: ${p1x(x.ba)} · Life expectancy: ${x.le.toFixed(1)}<br><span class="m">Click to open in People &amp; moves</span>`},
        i=>{st.s=i;save();showTab('people')});
      const sorted=matched.slice().sort((a,b)=>b.pcirpp-a.pcirpp);
      $('matTbl').innerHTML=`<thead><tr><th>State</th><th class="n">Political lean</th><th class="n">Cost of living</th><th class="n">Income, cost-adjusted</th><th class="n">Rent</th></tr></thead><tbody>`+
        (sorted.length?sorted.map(x=>`<tr data-s="${x.i}"><td>${x.name}</td><td class="n" style="color:${x.pvi>0.5?'var(--red)':x.pvi<-0.5?'var(--blue)':'var(--mute)'};font-weight:600">${fmtPvi(x.pvi)}</td><td class="n">${x.rpp.toFixed(1)}</td><td class="n">${fmtD(x.pcirpp)}</td><td class="n">${fmtD(x.rent)}</td></tr>`).join(''):'<tr><td colspan="5" style="text-align:center;color:var(--mute);padding:20px">No states match — try loosening a slider.</td></tr>')+'</tbody>';
      $('matTbl').onclick=e=>{const tr=e.target.closest('tr[data-s]');if(tr){st.s=+tr.dataset.s;save();showTab('people')}};
    } else if(lv==='cty'){
      const set=new Set(matched.map(x=>x.id));
      const svg=d3.select('#matMap').attr('viewBox','0 0 960 580');svg.selectAll('*').remove();
      const byId=Object.fromEntries(CMP_DATA.counties.map(c=>[c.id,c]));
      svg.append('g').selectAll('path').data(H.paths).join('path').attr('d',p=>p.d)
        .attr('fill',p=>set.has(p.id)?css('--s1'):css('--grid')).attr('stroke',css('--surface')).attr('stroke-width',.2).style('cursor','pointer')
        .on('mousemove',(e,p)=>{const c=byId[p.id];showTip(e,`<b>${p.name}, ${sAb(p.id)}</b> ${set.has(p.id)?'✓':''}${c&&c.pvi!=null?` · <b>PVI ${fmtPvi(c.pvi)}</b>`:''}<br>`+(c?`Pop: ${fmt(c.pop)} · Median income: ${fmtD(c.medInc)}<br>Home: $${fmt(Math.round(c.val/1000))}k · Rent: ${fmtD(c.rent)}<br>Bachelor’s degree: ${p1x(c.ba)} · Work from home: ${p1x(c.wfh)} · Commute: ${c.cmin.toFixed(1)} min<br><span class="m">Click to inspect county</span>`:'No figure'))})
        .on('mouseleave',hideTip)
        .on('click',(e,p)=>{if(!byId[p.id])return;showTab('soc');setTimeout(()=>soGo('st','c:'+p.id),250)});
      svg.append('g').selectAll('path').data(paths).join('path').attr('d',p=>p.d).attr('fill','none').attr('stroke',css('--ink')).attr('stroke-width',.6).attr('stroke-opacity',.55).style('pointer-events','none');
      const sorted=matched.slice().sort((a,b)=>b.pop-a.pop).slice(0,100);
      $('matTbl').innerHTML=`<thead><tr><th>County${matched.length>100?' (top 100)':''}</th><th class="n">Political lean</th><th class="n">Home value</th><th class="n">Rent</th><th class="n">Income</th></tr></thead><tbody>`+
        (sorted.length?sorted.map(c=>`<tr data-c="${c.id}" style="cursor:pointer"><td>${c.name}</td><td class="n" style="color:${c.pvi>0.5?'var(--red)':c.pvi<-0.5?'var(--blue)':'var(--mute)'};font-weight:600">${fmtPvi(c.pvi)}</td><td class="n">$${fmt(Math.round(c.val/1000))}k</td><td class="n">${fmtD(c.rent)}</td><td class="n">$${Math.round(c.medInc/1000)}k</td></tr>`).join(''):'<tr><td colspan="5" style="text-align:center;color:var(--mute);padding:20px">No counties match — try loosening a slider.</td></tr>')+'</tbody>';
      $('matTbl').onclick=e=>{const tr=e.target.closest('tr[data-c]');if(tr){showTab('soc');setTimeout(()=>soGo('st','c:'+tr.dataset.c),250)}};
    } else if(lv==='mt'){
      const svg=d3.select('#matMap').attr('viewBox','0 0 960 580');svg.selectAll('*').remove();
      svg.append('g').selectAll('path').data(paths).join('path').attr('d',p=>p.d).attr('fill',css('--page')).attr('stroke',css('--axis')).attr('stroke-width',.8);
      const pr=window._usaProj,set=new Set(matched.map(x=>x.mi)),rSc=d3.scaleSqrt().domain([0,7e6]).range([3,22]);
      const pts=CMP_DATA.metros.filter(m=>m.lon!=null&&pr([m.lon,m.lat])).sort((a,b)=>(b.commuters||0)-(a.commuters||0));
      const go=m=>{rh.m=m.mi;localStorage.wacRM=m.mi;location.hash='#labor'};
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx',m=>pr([m.lon,m.lat])[0]).attr('cy',m=>pr([m.lon,m.lat])[1]).attr('r',m=>rSc(m.commuters||0))
        .attr('fill',m=>set.has(m.mi)?css('--s1'):css('--grid')).attr('fill-opacity',.8).attr('stroke',css('--surface')).attr('stroke-width',.8).style('cursor','pointer')
        .on('mousemove',(e,m)=>showTip(e,`<b>${m.name}</b> ${set.has(m.mi)?'✓':''}<br>Earnings, cost-adjusted: ${m.earnAdj?fmtD(m.earnAdj):'–'} · Cost of living: ${m.rpp?m.rpp.toFixed(1):'–'}<br>Work from home: ${m.wfh!=null?p1x(m.wfh):'–'} · Car-free: ${m.cf!=null?p1x(m.cf):'–'} · Rush peaks ${m.peak!=null?clk(m.peak):'–'}<br><span class="m">Click to open its Labor tab</span>`))
        .on('mouseleave',hideTip).on('click',(e,m)=>go(m));
      const sorted=matched.slice().sort((a,b)=>(b.earnAdj||0)-(a.earnAdj||0));
      $('matTbl').innerHTML=`<thead><tr><th>Metro area</th><th class="n">Adj. earnings</th><th class="n">From home</th><th class="n">Car-free</th><th class="n">Peak</th></tr></thead><tbody>`+
        (sorted.length?sorted.map(m=>`<tr data-m="${m.mi}" style="cursor:pointer"><td>${m.name.split(', ')[0].split('-')[0]}, ${m.name.split(', ')[1]}</td><td class="n">${m.earnAdj?fmtD(m.earnAdj):'–'}</td><td class="n">${m.wfh!=null?p1x(m.wfh):'–'}</td><td class="n">${m.cf!=null?p1x(m.cf):'–'}</td><td class="n">${m.peak!=null?clk(m.peak):'–'}</td></tr>`).join(''):'<tr><td colspan="5">No metro area matches all filters.</td></tr>')+'</tbody>';
      $('matTbl').onclick=e=>{const tr=e.target.closest('tr[data-m]');if(tr)go(CMP_DATA.metros[+tr.dataset.m])};
    } else if(lv==='city'){
      const svg=d3.select('#matMap').attr('viewBox','0 0 960 580');svg.selectAll('*').remove();
      svg.append('g').selectAll('path').data(paths).join('path').attr('d',p=>p.d).attr('fill',css('--page')).attr('stroke',css('--axis')).attr('stroke-width',.8);
      const pr=window._usaProj, rSc=d3.scaleSqrt().domain([10000,4000000]).range([2.4,15]).clamp(true);
      const pts=matched.filter(c=>c.lon!=null&&c.lat!=null&&pr([c.lon,c.lat])).sort((a,b)=>b.pop-a.pop);
      svg.append('g').selectAll('circle').data(pts.slice(0,800)).join('circle')
        .attr('cx',c=>pr([c.lon,c.lat])[0]).attr('cy',c=>pr([c.lon,c.lat])[1]).attr('r',c=>rSc(c.pop))
        .attr('fill',css('--s1')).attr('fill-opacity',.7).attr('stroke',css('--surface')).attr('stroke-width',.6).style('cursor','pointer')
        .on('mousemove',(e,c)=>{showTip(e,`<b>${c.short}</b><br>Pop: ${fmt(c.pop)} · Med. inc: ${fmtD(c.medInc)}<br>Home: ${c.val?'$'+fmt(Math.round(c.val/1000))+'k':'–'} · Rent: ${fmtD(c.rent)}<br>BA+: ${c.ba!=null?p1x(c.ba):'–'} · No car: ${c.nocar!=null?p1x(c.nocar):'–'}<br><span class="m">Click to open city</span>`);d3.select(e.currentTarget).attr('stroke',css('--ink')).attr('stroke-width',1.6).raise()})
        .on('mouseleave',e=>{hideTip();d3.select(e.currentTarget).attr('stroke',css('--surface')).attr('stroke-width',.6)})
        .on('click',(e,c)=>openPlaceInSoc('city',c.mi,c.akey));
      const sorted=matched.slice(0,100);
      $('matTbl').innerHTML=`<thead><tr><th>City${matched.length>100?' (top 100 by pop)':''}</th><th class="n">Pop</th><th class="n">Home</th><th class="n">Rent</th><th class="n">Inc</th></tr></thead><tbody>`+
        (sorted.length?sorted.map(c=>`<tr data-idx="${c.idx}" style="cursor:pointer"><td>${c.short}</td><td class="n">${fmt(c.pop)}</td><td class="n">${c.val?'$'+fmt(Math.round(c.val/1000))+'k':'–'}</td><td class="n">${fmtD(c.rent)}</td><td class="n">${c.medInc?'$'+Math.round(c.medInc/1000)+'k':'–'}</td></tr>`).join(''):'<tr><td colspan="5" style="text-align:center;color:var(--mute);padding:20px">No cities match — try loosening a slider.</td></tr>')+'</tbody>';
      $('matTbl').onclick=e=>{const tr=e.target.closest('tr[data-idx]');if(tr){const c=CMP_DATA.cities[+tr.dataset.idx];openPlaceInSoc('city',c.mi,c.akey)}};
    } else {
      // Neighborhoods mode: U.S. 19-city bubble map (when All cities) OR Rent vs Income scatter plot (when single city)
      const svg=d3.select('#matMap');svg.selectAll('*').remove();
      if(cmpSt.mcity==='all'){
        svg.attr('viewBox','0 0 960 580');
        svg.append('g').selectAll('path').data(paths).join('path').attr('d',p=>p.d).attr('fill',css('--page')).attr('stroke',css('--axis')).attr('stroke-width',.8);
        const byC=PL.nc.map((nm,ci)=>{
          const allN=CMP_DATA.nbs.filter(x=>x.ci===ci), mN=matched.filter(x=>x.ci===ci);
          const lon=d3.mean(allN,x=>x.lon), lat=d3.mean(allN,x=>x.lat);
          return{ci,nm,tot:allN.length,m:mN.length,lon,lat};
        });
        const pr=window._usaProj, rSc=d3.scaleSqrt().domain([0,d3.max(byC,d=>d.tot)||200]).range([5,24]);
        svg.append('g').selectAll('circle').data(byC.sort((a,b)=>b.m-a.m)).join('circle')
          .attr('cx',d=>pr([d.lon,d.lat])[0]).attr('cy',d=>pr([d.lon,d.lat])[1]).attr('r',d=>d.m?Math.max(5,rSc(d.m)):4)
          .attr('fill',d=>d.m?css('--s1'):css('--grid')).attr('fill-opacity',.82).attr('stroke',css('--surface')).attr('stroke-width',1.2).style('cursor','pointer')
          .on('mousemove',(e,d)=>showTip(e,`<b>${d.nm}</b><br><b>${d.m}</b> of ${d.tot} neighborhoods match<br><span class="m">Click to filter to ${d.nm}</span>`))
          .on('mouseleave',hideTip)
          .on('click',(e,d)=>{cmpSt.mcity=String(d.ci);$('matCity').value=cmpSt.mcity;drawMatcher()});
        const lg=svg.append('g'), lbox=[];
        for(const d of byC.filter(x=>x.m>0).sort((a,b)=>b.m-a.m)){
          const [cx,cy]=pr([d.lon,d.lat]), rr=Math.max(5,rSc(d.m));
          const txt=lg.append('text').attr('class','band-l').attr('x',cx).attr('y',cy-rr-4).attr('text-anchor','middle').attr('font-size',11).text(`${d.nm.split(',')[0]} (${d.m})`);
          const bb=txt.node().getBBox(), b1={x:bb.x-2,y:bb.y-1,w:bb.width+4,h:bb.height+2};
          const hit=b=>lbox.some(o=>b.x<o.x+o.w&&o.x<b.x+b.w&&b.y<o.y+o.h&&o.y<b.y+b.h);
          if(hit(b1)){
            txt.attr('y',cy+rr+13);const bb2=txt.node().getBBox(), b2={x:bb2.x-2,y:bb2.y-1,w:bb2.width+4,h:bb2.height+2};
            if(hit(b2))txt.remove();else lbox.push(b2);
          } else lbox.push(b1);
        }
      } else {
        // Rent vs Household Income scatter of all neighborhoods in selected city
        const W=580, Hh=380, mg={t:16,r:18,b:40,l:58};
        svg.attr('viewBox',`0 0 ${W} ${Hh}`);
        const pts=list.filter(x=>x.medInc&&x.rent), mSet=new Set(matched.map(x=>x.idx));
        const x=d3.scaleLinear().domain([0,d3.max(pts,d=>d.rent)*1.08||3000]).nice().range([mg.l,W-mg.r]);
        const y=d3.scaleLinear().domain([0,d3.max(pts,d=>d.medInc)*1.08||150000]).nice().range([Hh-mg.b,mg.t]);
        const r=d3.scaleSqrt().domain([0,d3.max(pts,d=>d.pop)||100000]).range([3,11]);
        svg.append('g').attr('class','gl').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(5).tickSize(-(Hh-mg.t-mg.b)).tickFormat(''));
        svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
        svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(5).tickFormat(v=>'$'+fmt(v)));
        svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(v=>'$'+Math.round(v/1000)+'k'));
        svg.append('text').attr('x',W-mg.r).attr('y',Hh-6).attr('text-anchor','end').attr('font-size',11.5).attr('fill',css('--mute')).text('Median monthly rent →');
        svg.append('text').attr('x',mg.l+4).attr('y',mg.t+10).attr('font-size',11.5).attr('fill',css('--mute')).text('↑ Median household income');
        svg.append('g').selectAll('circle').data(pts.slice().sort((a,b)=>mSet.has(a.idx)-mSet.has(b.idx))).join('circle')
          .attr('cx',d=>x(d.rent)).attr('cy',d=>y(d.medInc)).attr('r',d=>r(d.pop))
          .attr('fill',d=>mSet.has(d.idx)?css('--s1'):css('--axis')).attr('fill-opacity',d=>mSet.has(d.idx)?.82:.28)
          .attr('stroke',d=>mSet.has(d.idx)?css('--surface'):'none').attr('stroke-width',.8).style('cursor','pointer')
          .on('mousemove',(e,d)=>showTip(e,`<b>${d.name}</b> (${d.city}) ${mSet.has(d.idx)?'✓':''}<br>Pop: ${fmt(d.pop)} · Med. inc: ${fmtD(d.medInc)}<br>Rent: ${fmtD(d.rent)} · Home: ${d.val?'$'+fmt(Math.round(d.val/1000))+'k':'–'}<br>BA+: ${d.ba!=null?p1x(d.ba):'–'} · No car: ${d.nocar!=null?p1x(d.nocar):'–'}<br><span class="m">Click to open neighborhood</span>`))
          .on('mouseleave',hideTip)
          .on('click',(e,d)=>openPlaceInSoc('nb',d.mi,d.akey));
      }
      const sorted=matched.slice().sort((a,b)=>b.pop-a.pop).slice(0,100);
      $('matTbl').innerHTML=`<thead><tr><th>Neighborhood${matched.length>100?' (top 100 by pop)':''}</th><th class="n">Pop</th><th class="n">Home</th><th class="n">Rent</th><th class="n">Inc</th></tr></thead><tbody>`+
        (sorted.length?sorted.map(c=>`<tr data-idx="${c.idx}" style="cursor:pointer"><td>${c.name}${cmpSt.mcity==='all'?` <span style="color:var(--mute);font-size:12px">${c.city.split(',')[0]}</span>`:''}</td><td class="n">${fmt(c.pop)}</td><td class="n">${c.val?'$'+fmt(Math.round(c.val/1000))+'k':'–'}</td><td class="n">${fmtD(c.rent)}</td><td class="n">${c.medInc?'$'+Math.round(c.medInc/1000)+'k':'–'}</td></tr>`).join(''):'<tr><td colspan="5" style="text-align:center;color:var(--mute);padding:20px">No neighborhoods match — try loosening a slider.</td></tr>')+'</tbody>';
      $('matTbl').onclick=e=>{const tr=e.target.closest('tr[data-idx]');if(tr){const c=CMP_DATA.nbs[+tr.dataset.idx];openPlaceInSoc('nb',c.mi,c.akey)}};
    }
  }

  /* ==================== 5. UNIVERSAL QUICK SEARCH & SHAREABLE URL ==================== */
  let qIdx=[], qAct=-1;
  function buildSearchIndex(){
    if(!F)return;
    const out=F.states.map((n,i)=>({t:'st',i,l:n,sub:ABBR[i],k:(n+' '+ABBR[i]).toLowerCase()}));
    if(H&&H.metros){
      H.metros.forEach((m,i)=>out.push({t:'mt',i,l:m.n,sub:'Metro area',k:m.n.toLowerCase()}));
    }
    if(PL){
      PL.c.forEach(v=>{const l=`${v[0]}, ${v[1]}`;out.push({t:'city',mi:v[2],ak:v[3],l,sub:'City',k:l.toLowerCase()})});
      PL.n.forEach(v=>{const c=PL.nc[v[1]], l=`${v[0]}, ${c}`;out.push({t:'nb',mi:v[2],ak:v[3],l:`${v[0]} (${c.split(',')[0]})`,sub:'Neighborhood',k:l.toLowerCase()})});
    }
    if(H&&H.paths){
      H.paths.forEach(p=>{const ab=sAb(p.id), lbl=`${p.name} County, ${ab}`;out.push({t:'cty',id:p.id,l:lbl,sub:'County',k:(lbl+' '+p.name+' '+ab).toLowerCase()})});
    }
    qIdx=out;
  }
  function setupSearch(){
    const inp=$('qSearch'), drop=$('qDrop');
    if(!inp||inp._wired)return;
    inp._wired=true;
    let cur=[];
    const render=()=>{
      const q=inp.value.trim().toLowerCase();
      if(!q){drop.hidden=true;cur=[];return}
      if(!PL)loadPlaces().then(()=>{if(inp.value.trim())render()});
      if(qIdx.length<=51&&H&&H.paths)buildSearchIndex();
      const res=[];
      for(const it of qIdx){
        const pos=it.k.indexOf(q);
        if(pos<0)continue;
        const prio=it.t==='st'?0:it.t==='mt'?8:it.t==='city'?12:it.t==='nb'?16:22;
        const score=prio+(pos===0?0:50)+it.l.length*.01;
        res.push({it,score});
      }
      res.sort((a,b)=>a.score-b.score);
      cur=res.slice(0,12).map(x=>x.it);
      qAct=cur.length?0:-1;
      if(!cur.length){drop.innerHTML='<div class="qitem" style="cursor:default;color:var(--mute)">No matching place found</div>';drop.hidden=false;return}
      drop.innerHTML=cur.map((it,idx)=>`<div class="qitem${idx===qAct?' act':''}" data-i="${idx}"><span>${it.l}</span><span class="qt">${it.sub}</span></div>`).join('');
      drop.hidden=false;
    };
    const choose=it=>{
      if(!it)return;
      inp.value='';drop.hidden=true;
      if(it.t==='st'){
        st.s=it.i;if(typeof es!=='undefined'){es.place='s:'+it.i;localStorage.wacEP=es.place}save();
        if(curTab==='soc'||curTab==='fam'||curTab==='home'){soGo('st','s:'+it.i)}
        else if(curTab==='health'){drawHealth()}
        else if(curTab==='cmp'){cmpSt.clv='st';cmpSt.a=it.i;cmpPopulatePickers(true);drawCmp()}
        else all();
      } else if(it.t==='cty'){
        const target=(curTab==='fam'||curTab==='home')?curTab:'soc';
        showTab(target);
        const go=()=>{if(SO&&SOC)soGo('st','c:'+it.id);else setTimeout(go,150)};
        go();
      } else if(it.t==='mt'){
        openPlaceInSoc('city',it.i,'');
      } else if(it.t==='city'){
        openPlaceInSoc('city',it.mi,it.ak);
      } else if(it.t==='nb'){
        openPlaceInSoc('nb',it.mi,it.ak);
      }
    };
    inp.onfocus=()=>{if(!PL)loadPlaces();needH().then(()=>{buildSearchIndex();if(inp.value.trim())render()})};
    inp.oninput=render;
    inp.onkeydown=e=>{
      if(drop.hidden||!cur.length)return;
      if(e.key==='ArrowDown'){e.preventDefault();qAct=(qAct+1)%cur.length;drop.querySelectorAll('.qitem').forEach((el,i)=>el.classList.toggle('act',i===qAct))}
      else if(e.key==='ArrowUp'){e.preventDefault();qAct=(qAct-1+cur.length)%cur.length;drop.querySelectorAll('.qitem').forEach((el,i)=>el.classList.toggle('act',i===qAct))}
      else if(e.key==='Enter'){e.preventDefault();choose(cur[Math.max(0,qAct)])}
      else if(e.key==='Escape'){drop.hidden=true}
    };
    drop.onclick=e=>{const el=e.target.closest('.qitem[data-i]');if(el)choose(cur[+el.dataset.i])};
    document.addEventListener('click',e=>{if(!e.target.closest('.qsearch'))drop.hidden=true});

    $('qShare').onclick=()=>{
      syncUrl(curTab);
      const url=location.href;
      if(navigator.clipboard&&navigator.clipboard.writeText){
        navigator.clipboard.writeText(url).then(()=>{$('qShare').textContent='Link copied ✓';setTimeout(()=>{$('qShare').textContent='Copy shareable link'},1800)}).catch(()=>prompt('Shareable link:',url));
      } else prompt('Shareable link:',url);
    };
  }

  /* ==================== 6. FRED EVERYDAY PRICES, INFLATION & BIG MAC INDEX ==================== */
  let PR=null, WL=null;
  const prSt={item:'bigmac',mode:'nom'};
  const wlSt={grp:'nw',mode:'sh'};

  function loadEconExtras(){
    if($('eJump')&&!$('eJump')._wired){
      $('eJump')._wired=true;
      $('eJump').onclick=e=>{const b=e.target.closest('button[data-to]');if(b&&$(b.dataset.to))$(b.dataset.to).scrollIntoView({behavior:'smooth',block:'start'})};
    }
    if(!PR){
      $('prSub').innerHTML='<div class="skel" style="width:65%;height:16px"></div>';
      J('prices.json').then(d=>{PR=d;setupPrices();drawPrices()}).catch(()=>{$('prSub').textContent='The prices dataset couldn’t be loaded.'});
    } else drawPrices();
    if(!WL){
      $('wlSub').innerHTML='<div class="skel" style="width:65%;height:16px"></div>';
      J('wealth.json').then(d=>{WL=d;setupWealth();drawWealth()}).catch(()=>{$('wlSub').textContent='The wealth dataset couldn’t be loaded.'});
    } else drawWealth();
  }

  function setupPrices(){
    if($('prItem').options.length)return;
    $('prYr').innerHTML=PR.cpi.slice().reverse().map(([y])=>`<option value="${y}">${y}</option>`).join('');
    $('prYr').value='1980';
    const updCalc=()=>{
      const amt=Math.max(0,+$('prAmt').value||0), yr=+$('prYr').value;
      const base=PR.cpi[PR.cpi.length-1], row=PR.cpi.find(x=>x[0]===yr)||base;
      const eq=amt*(base[1]/row[1]), pctUp=(base[1]/row[1]-1)*100;
      $('prEq').textContent=`≈ $${fmt(eq<100?+eq.toFixed(2):Math.round(eq))} in ${base[0]} (${pctUp>=0?'+':'−'}${fmt(Math.round(Math.abs(pctUp)))}% cumulative inflation)`;
    };
    $('prAmt').oninput=updCalc;$('prYr').onchange=updCalc;updCalc();

    $('prItem').innerHTML=Object.entries(PR.items).map(([k,v])=>`<option value="${k}">${v.n} (${v.u})</option>`).join('');
    $('prItem').value=prSt.item;
    $('prItem').onchange=e=>{prSt.item=e.target.value;drawPrices()};
    $('prMode').onclick=e=>{const b=e.target.closest('button');if(!b)return;prSt.mode=b.dataset.v;drawPrices()};
  }

  function drawPrices(){
    if(!PR||$('tabEcon').hidden)return;
    const key=prSt.item, it=PR.items[key], isRate=key==='mort';
    if(isRate&&prSt.mode!=='nom')prSt.mode='nom';
    for(const b of $('prMode').children){
      b.setAttribute('aria-pressed',b.dataset.v===prSt.mode);
      b.disabled=isRate&&b.dataset.v!=='nom';
    }
    const cpiMap=Object.fromEntries(PR.cpi), baseCpi=PR.cpi[PR.cpi.length-1][1], baseYr=PR.base_yr;
    const wageMap=Object.fromEntries(PR.wage);
    const pts=it.d.map(([y,v])=>{
      const c=cpiMap[y], w=wageMap[y];
      const real=c?v*(baseCpi/c):null;
      const hrs=w?v/w:null;
      return{y,nom:v,real,hrs,mins:hrs!=null?hrs*60:null};
    });
    const isHome=key==='home', isWork=prSt.mode==='work';
    const valOf=d=>prSt.mode==='nom'?d.nom:prSt.mode==='real'?d.real:(isHome?(d.hrs!=null?d.hrs/2080:null):d.mins);
    const fmtVal=v=>{
      if(v==null)return'–';
      if(isRate)return v.toFixed(2)+'%';
      if(isWork)return isHome?v.toFixed(1)+' yrs':(v>=120?(v/60).toFixed(1)+' hrs':v.toFixed(0)+' min');
      if(isHome)return'$'+fmt(Math.round(v));
      return key==='elec'?'$'+v.toFixed(3):'$'+v.toFixed(2);
    };
    const valid=pts.filter(d=>valOf(d)!=null);
    const first=valid[0], last=valid[valid.length-1], peak=valid.reduce((a,b)=>valOf(b)>valOf(a)?b:a);
    const pctCh=valOf(first)?((valOf(last)/valOf(first)-1)*100):0;

    $('prH').textContent=`What things cost: ${it.n} (${first.y}–${last.y})`;
    $('prSub').textContent=`Track everyday U.S. prices from FRED & The Economist — toggle between sticker prices, ${baseYr} inflation-adjusted dollars, and how much work time at average wages it takes to buy them.`;
    $('prTiles').innerHTML=[
      [fmtVal(valOf(last)),`${it.n} (${last.y})`,isWork?'at average U.S. hourly wage':`nominal: ${fmtVal(last.nom)}`],
      [fmtVal(valOf(first)),`Back in ${first.y}`,`${pctCh>=0?'+':'−'}${Math.abs(pctCh).toFixed(0)}% since ${first.y}`],
      [fmtVal(valOf(peak)),`Peak (${peak.y})`,isRate?'annual average rate':`nominal in ${peak.y}: ${isHome?'$'+fmt(Math.round(peak.nom)):'$'+peak.nom.toFixed(key==='elec'?3:2)}`],
      [last.mins!=null?(isHome?(last.hrs/2080).toFixed(1)+' yrs':last.mins.toFixed(0)+' min'):'–',isHome?'Years of avg wages (2026)':'Minutes of work today',wageMap[last.y]?`avg wage $${wageMap[last.y].toFixed(2)}/hr`:'']
    ].map(([v,l,m])=>`<div class="tile"><b>${v}</b><span>${l}</span><span class="m">${m}</span></div>`).join('');

    const W=Math.max(320,$('prChart').clientWidth||900), Hh=260, mg={l:62,r:20,t:16,b:28};
    const x=d3.scaleLinear().domain(d3.extent(valid,d=>d.y)).range([mg.l,W-mg.r]);
    const y=d3.scaleLinear().domain([0,d3.max(valid,valOf)*1.12]).nice().range([Hh-mg.b,mg.t]);
    const svg=d3.select('#prChart').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();
    svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
    svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(v=>isHome&&!isWork?'$'+Math.round(v/1000)+'k':fmtVal(v)).tickSize(0)).call(g=>g.select('path').remove());
    svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(Math.min(10,W/75)).tickFormat(d3.format('d')));
    svg.append('path').datum(valid).attr('fill',css('--s1')).attr('fill-opacity',.14).attr('d',d3.area().x(d=>x(d.y)).y0(Hh-mg.b).y1(d=>y(valOf(d))));
    svg.append('path').datum(valid).attr('fill','none').attr('stroke',css('--s1')).attr('stroke-width',2.5).attr('d',d3.line().x(d=>x(d.y)).y(d=>y(valOf(d))));
    svg.append('circle').attr('cx',x(peak.y)).attr('cy',y(valOf(peak))).attr('r',4).attr('fill',css('--red'));
    svg.append('text').attr('x',x(peak.y)).attr('y',y(valOf(peak))-8).attr('text-anchor',peak.y>last.y-4?'end':'middle').attr('font-size',11.5).attr('font-weight',650).attr('fill',css('--red')).text(`Peak ${peak.y}: ${fmtVal(valOf(peak))}`);

    const cross=svg.append('line').attr('y1',mg.t).attr('y2',Hh-mg.b).attr('stroke',css('--ink')).attr('opacity',0);
    const dot=svg.append('circle').attr('r',4.5).attr('fill',css('--s1')).attr('stroke',css('--surface')).attr('stroke-width',1.5).attr('opacity',0);
    svg.append('rect').attr('x',mg.l).attr('y',mg.t).attr('width',W-mg.l-mg.r).attr('height',Hh-mg.t-mg.b).attr('fill','transparent')
      .on('mousemove',e=>{const [px]=d3.pointer(e),yv=x.invert(px),d=valid.reduce((a,b)=>Math.abs(b.y-yv)<Math.abs(a.y-yv)?b:a);
        cross.attr('x1',x(d.y)).attr('x2',x(d.y)).attr('opacity',.5);dot.attr('cx',x(d.y)).attr('cy',y(valOf(d))).attr('opacity',1);
        showTip(e,`<b>${it.n} (${d.y})</b><br>Nominal: <b>${isRate?d.nom.toFixed(2)+'%':isHome?'$'+fmt(Math.round(d.nom)):'$'+d.nom.toFixed(key==='elec'?3:2)}</b>`
          +(!isRate&&d.real!=null?`<br>In ${baseYr} dollars: ${isHome?'$'+fmt(Math.round(d.real)):'$'+d.real.toFixed(key==='elec'?3:2)}`:'')
          +(!isRate&&d.mins!=null?`<br>Work time: ${isHome?(d.hrs/2080).toFixed(1)+' yrs of avg pay':d.mins.toFixed(0)+' min at avg wage'}`:''))})
      .on('mouseleave',()=>{cross.attr('opacity',0);dot.attr('opacity',0);hideTip()});
    $('prItemNote').textContent=`Source: ${it.s}. Annual average values.`;

    // Global Big Mac Index bars
    const bm=PR.bm_world, usBm=bm.find(x=>x[0]==='United States'), usP=usBm?usBm[1]:6;
    $('prBmH').textContent=`Global Big Mac Index (${PR.bm_date.slice(0,7)}): price of a Big Mac in U.S. dollars`;
    $('prBmK').innerHTML=[['--s1','Costs more than in the U.S.'],['--s2','United States'],['--s3','Costs less']].map(([c,l])=>`<span><span class="sw" style="background:${css(c)}"></span>${l}</span>`).join('')+'<span>One month’s price, so the U.S. figure can differ from the yearly average above.</span>';
    const bw=Math.max(320,$('prBm').clientWidth||900), lw=Math.min(155,bw*.32), rh=21, bh=bm.length*rh+10;
    const bx=d3.scaleLinear().domain([0,d3.max(bm,d=>d[1])*1.1]).range([lw,bw-60]);
    const bsvg=d3.select('#prBm').attr('viewBox',`0 0 ${bw} ${bh}`);bsvg.selectAll('*').remove();
    bm.forEach(([nm,pr,raw],k)=>{
      const yy=k*rh, isU=nm==='United States';
      bsvg.append('text').attr('x',lw-8).attr('y',yy+14).attr('text-anchor','end').attr('font-size',12).attr('font-weight',isU?700:400).attr('fill',css('--ink')).text(nm);
      bsvg.append('rect').attr('x',lw).attr('y',yy+3).attr('width',Math.max(2,bx(pr)-lw)).attr('height',rh-6).attr('rx',2).attr('fill',isU?css('--s2'):pr>usP?css('--s1'):css('--s3')).attr('opacity',isU?1:.8)
        .on('mousemove',e=>showTip(e,`<b>${nm}</b> (${PR.bm_date.slice(0,7)})<br>Big Mac price: <b>$${pr.toFixed(2)}</b>`+(isU?'<br><span class="m">U.S. benchmark</span>':`<br>${raw>=0?'+':'−'}${Math.abs(raw).toFixed(1)}% vs. U.S. price`))).on('mouseleave',hideTip);
      bsvg.append('text').attr('x',bx(pr)+6).attr('y',yy+14).attr('font-size',11.5).attr('font-weight',isU?700:400).attr('fill',css('--mute')).text('$'+pr.toFixed(2));
    });
  }

  /* ==================== 7. FEDERAL RESERVE DFA AMERICAN WEALTH & TAXES ==================== */
  function setupWealth(){
    if($('wlGrp')._wired)return;
    $('wlGrp')._wired=true;
    $('wlGrp').onclick=e=>{const b=e.target.closest('button');if(!b)return;wlSt.grp=b.dataset.v;drawWealth()};
    $('wlMode').onclick=e=>{const b=e.target.closest('button');if(!b)return;wlSt.mode=b.dataset.v;drawWealth()};
    $('txInc').oninput=drawTaxCalc;$('txFil').onchange=drawTaxCalc;
  }

  function drawWealth(){
    if(!WL||$('tabEcon').hidden)return;
    for(const b of $('wlGrp').children)b.setAttribute('aria-pressed',b.dataset.v===wlSt.grp);
    for(const b of $('wlMode').children)b.setAttribute('aria-pressed',b.dataset.v===wlSt.mode);

    const PL=s=>({'99th–99.9th %':'Next 0.9%','90th–99th %':'Next 9%','50th–90th %':'Middle 40%','80th–99th %':'Next 19%','60th–80th %':'Upper-middle fifth','40th–60th %':'Middle fifth','20th–40th %':'Lower-middle fifth','Bottom 20%':'Bottom fifth'})[s]||s;
    for(const g of [WL.nw,WL.inc])g.k=g.k.map(PL);
    const G=WL[wlSt.grp], qs=WL.q, nq=qs.length, K=G.k;
    const cols=['--s8','--s2','--s4','--s1','--s3','--s7'];
    const qYear=q=>+q.slice(0,4)+((+q.slice(6)-1)/4);
    const xs=qs.map(qYear);

    // KPI Tiles (always from latest quarter)
    const tot0=d3.sum(WL.nw.real,a=>a[0]), totL=d3.sum(WL.nw.real,a=>a[nq-1]);
    const top1Sh=WL.nw.sh[0][nq-1]+WL.nw.sh[1][nq-1], top1R=WL.nw.real[0][nq-1]+WL.nw.real[1][nq-1];
    const midSh=WL.nw.sh[3][nq-1], midR=WL.nw.real[3][nq-1];
    const botSh=WL.nw.sh[4][nq-1], botR=WL.nw.real[4][nq-1];
    $('wlSub').textContent=`Between ${qs[0]} and ${qs[nq-1]}, total inflation-adjusted U.S. household net worth grew ${(totL/tot0).toFixed(1)}× — from $${tot0.toFixed(1)} trillion to $${totL.toFixed(1)} trillion (in 2026 dollars). Toggle “Share of the pie” vs. “Growing pie” to see both sides of the story.`;
    $('wlTiles').innerHTML=[
      [`$${totL.toFixed(1)}T`,`Total U.S. net worth (${qs[nq-1]})`,`up from $${tot0.toFixed(1)}T in 1989 (real)`],
      [`${top1Sh.toFixed(1)}%`,`Top 1% share ($${top1R.toFixed(1)}T)`,`Top 0.1% alone: ${WL.nw.sh[0][nq-1].toFixed(1)}% ($${WL.nw.real[0][nq-1].toFixed(1)}T)`],
      [`${midSh.toFixed(1)}%`,`Middle 40% ($${midR.toFixed(1)}T): between the bottom half and the top 10%`,`was ${WL.nw.sh[3][0].toFixed(1)}% ($${WL.nw.real[3][0].toFixed(1)}T) in 1989`],
      [`${botSh.toFixed(1)}%`,`Bottom 50% ($${botR.toFixed(1)}T)`,`was ${WL.nw.sh[4][0].toFixed(1)}% ($${WL.nw.real[4][0].toFixed(1)}T) in 1989`]
    ].map(([v,l,m])=>`<div class="tile"><b>${v}</b><span>${l}</span><span class="m">${m}</span></div>`).join('');

    $('wlLeg').innerHTML=K.map((nm,i)=>`<span><span class="sw" style="background:${css(cols[i%cols.length])}"></span>${nm}</span>`).join('');

    const W=Math.max(320,$('wlChart').clientWidth||900), Hh=300, mg={l:56,r:20,t:14,b:28};
    const x=d3.scaleLinear().domain([xs[0],xs[nq-1]]).range([mg.l,W-mg.r]);
    const svg=d3.select('#wlChart').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();

    const isSh=wlSt.mode==='sh', isLine=wlSt.mode==='line';
    const src=isSh||isLine?G.sh:G.real;
    const rows=d3.range(nq).map(j=>{const o={x:xs[j],q:qs[j]};K.forEach((_,i)=>o['c'+i]=src[i][j]);return o});

    if(isLine){
      const ymax=d3.max(G.sh,a=>d3.max(a))*1.12;
      const y=d3.scaleLinear().domain([0,ymax]).nice().range([Hh-mg.b,mg.t]);
      svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
      svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(d=>d+'%').tickSize(0)).call(g=>g.select('path').remove());
      svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(Math.min(10,W/75)).tickFormat(d3.format('d')));
      K.forEach((nm,i)=>{
        svg.append('path').datum(rows).attr('fill','none').attr('stroke',css(cols[i%cols.length])).attr('stroke-width',2.4)
          .attr('d',d3.line().x(d=>x(d.x)).y(d=>y(d['c'+i])));
      });
    } else {
      const keys=K.map((_,i)=>'c'+i).reverse();
      const stack=d3.stack().keys(keys)(rows);
      const ymax=isSh?100:d3.max(stack[stack.length-1],d=>d[1])*1.05;
      const y=d3.scaleLinear().domain([0,ymax]).range([Hh-mg.b,mg.t]);
      svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
      svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(d=>isSh?d+'%':'$'+Math.round(d)+'T').tickSize(0)).call(g=>g.select('path').remove());
      svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(Math.min(10,W/75)).tickFormat(d3.format('d')));
      svg.append('g').selectAll('path').data(stack).join('path')
        .attr('fill',sr=>css(cols[+sr.key.slice(1)%cols.length])).attr('opacity',.88)
        .attr('d',d3.area().x(d=>x(d.data.x)).y0(d=>y(d[0])).y1(d=>y(d[1])));
      // Direct band labels near the right half where bands are tall enough
      for(const sr of stack){
        const idx=+sr.key.slice(1), dL=sr[nq-1], hPx=y(dL[0])-y(dL[1]);
        if(hPx>18){
          const c=css(cols[idx%cols.length]), ink=d3.hsl(c).l>.56?'#191919':'#fff';
          svg.append('text').attr('x',x(xs[nq-1])-8).attr('y',(y(dL[0])+y(dL[1]))/2+4).attr('text-anchor','end').attr('font-size',11.5).attr('font-weight',650).attr('fill',ink).style('pointer-events','none')
            .text(`${K[idx]} · ${isSh?G.sh[idx][nq-1].toFixed(1)+'%':'$'+G.real[idx][nq-1].toFixed(1)+'T'}`);
        }
      }
    }

    const cross=svg.append('line').attr('y1',mg.t).attr('y2',Hh-mg.b).attr('stroke',css('--ink')).attr('opacity',0);
    svg.append('rect').attr('x',mg.l).attr('y',mg.t).attr('width',W-mg.l-mg.r).attr('height',Hh-mg.t-mg.b).attr('fill','transparent')
      .on('mousemove',e=>{const [px]=d3.pointer(e),xv=x.invert(px),j=d3.bisector(d=>d).center(xs,xv);
        cross.attr('x1',x(xs[j])).attr('x2',x(xs[j])).attr('opacity',.5);
        const totJ=d3.sum(G.real,a=>a[j]);
        showTip(e,`<b>${qs[j]}</b> <span class="m">Total: $${totJ.toFixed(1)}T (2026 $)</span><br>`+
          K.map((nm,i)=>`<span class="sw" style="background:${css(cols[i%cols.length])}"></span>${nm}: <b>${G.sh[i][j].toFixed(1)}%</b> ($${G.real[i][j].toFixed(1)}T)`).join('<br>'))})
      .on('mouseleave',()=>{cross.attr('opacity',0);hideTip()});
    $('wlNote').textContent=(wlSt.grp==='nw'?'Households lined up by wealth. Next 0.9%: the rest of the top 1%. Next 9%: the rest of the top 10%. Middle 40%: from there down to the halfway point. ':wlSt.grp==='inc'?'Households lined up by income. Next 19%: the rest of the top 20%. ':'')+(isSh?`Each band shows that group’s percentage share of all U.S. household net worth (${qs[0]}–${qs[nq-1]}).`:isLine?`Percentage share of U.S. household net worth for each group (${qs[0]}–${qs[nq-1]}).`:`Inflation-adjusted net worth in 2026 dollars ($ trillions), showing how much the total pie expanded since 1989.`);

    // Asset mix stacked horizontal bars (latest quarter)
    const ML=['Stocks & funds','Private business','Real estate','Pensions & other'];
    const MC=['--s1','--s7','--s3','--s4'];
    $('wlMixLeg').innerHTML=ML.map((l,i)=>`<span><span class="sw" style="background:${css(MC[i])}"></span>${l}</span>`).join('');
    const mixRows=WL.nw.k.map((nm,i)=>{const m=WL.nw.mix[i];return[nm,[m.eq,m.biz,m.re,m.pen+m.oth],i<2]});
    stack('wlMix',mixRows,ML,MC);

    // Top marginal tax rate chart (1913-2026)
    const TD=WL.tax_top, tw=Math.max(280,$('wlTax').clientWidth||480), th=220, tm={l:42,r:14,t:12,b:26};
    const tx=d3.scaleLinear().domain([TD[0][0],TD[TD.length-1][0]]).range([tm.l,tw-tm.r]);
    const ty=d3.scaleLinear().domain([0,110]).range([th-tm.b,tm.t]);
    const tsvg=d3.select('#wlTax').attr('viewBox',`0 0 ${tw} ${th}`);tsvg.selectAll('*').remove();
    tsvg.append('g').attr('class','gl').attr('transform',`translate(${tm.l},0)`).call(d3.axisLeft(ty).ticks(5).tickSize(-(tw-tm.l-tm.r)).tickFormat(''));
    tsvg.append('g').attr('class','axis').attr('transform',`translate(${tm.l},0)`).call(d3.axisLeft(ty).ticks(5).tickFormat(d=>d+'%').tickSize(0)).call(g=>g.select('path').remove());
    tsvg.append('g').attr('class','axis').attr('transform',`translate(0,${th-tm.b})`).call(d3.axisBottom(tx).ticks(6).tickFormat(d3.format('d')));
    tsvg.append('path').datum(TD).attr('fill',css('--s2')).attr('fill-opacity',.14).attr('d',d3.area().curve(d3.curveStepAfter).x(d=>tx(d[0])).y0(th-tm.b).y1(d=>ty(d[1])));
    tsvg.append('path').datum(TD).attr('fill','none').attr('stroke',css('--s2')).attr('stroke-width',2.2).attr('d',d3.line().curve(d3.curveStepAfter).x(d=>tx(d[0])).y(d=>ty(d[1])));
    tsvg.append('text').attr('x',tx(1945)).attr('y',ty(94)-6).attr('text-anchor','middle').attr('font-size',10.5).attr('fill',css('--mute')).attr('stroke',css('--surface')).attr('stroke-width',4).attr('paint-order','stroke').text('WWII peak: 94%');
    tsvg.append('text').attr('x',tx(2025)).attr('y',ty(37)-6).attr('text-anchor','end').attr('font-size',11).attr('font-weight',650).attr('fill',css('--s2')).text('37%');
    const tcross=tsvg.append('line').attr('y1',tm.t).attr('y2',th-tm.b).attr('stroke',css('--ink')).attr('opacity',0);
    tsvg.append('rect').attr('x',tm.l).attr('y',tm.t).attr('width',tw-tm.l-tm.r).attr('height',th-tm.t-tm.b).attr('fill','transparent')
      .on('mousemove',e=>{const [px]=d3.pointer(e),yv=tx.invert(px),d=TD.reduce((a,b)=>Math.abs(b[0]-yv)<Math.abs(a[0]-yv)?b:a);
        tcross.attr('x1',tx(d[0])).attr('x2',tx(d[0])).attr('opacity',.5);
        showTip(e,`<b>${d[0]}</b><br>Top marginal federal tax rate: <b>${d[1].toFixed(1)}%</b>`)})
      .on('mouseleave',()=>{tcross.attr('opacity',0);hideTip()});

    drawTaxCalc();
  }

  function drawTaxCalc(){
    if(!WL)return;
    const inc=Math.max(0,+$('txInc').value||0), married=$('txFil').value==='m';
    let tax=0, marg=10;
    const rows=WL.tax_br.map(([rate,sLo,sHi,mLo,mHi])=>{
      const lo=married?mLo:sLo, hi=married?mHi:sHi;
      const inBr=inc>lo?Math.min(inc,hi??inc)-lo:0;
      if(inc>lo)marg=rate;
      const brTax=inBr*(rate/100);
      tax+=brTax;
      return{rate,lo,hi,inBr,brTax,active:inc>lo&&(hi==null||inc<=hi)};
    });
    const eff=inc>0?(tax/inc*100):0;
    $('txEst').innerHTML=`Marginal bracket: <b>${marg}%</b> · Estimated federal tax: <b>$${fmt(Math.round(tax))}</b> · Effective rate: <b>${eff.toFixed(1)}%</b>`;
    $('wlBrTbl').innerHTML=`<thead><tr><th>Rate</th><th>Taxable income (${married?'married joint':'single'})</th><th class="n">Tax in bracket</th></tr></thead><tbody>`+
      rows.map(r=>`<tr${r.active?' style="font-weight:700;background:var(--mid)"':''}><td>${r.rate}%</td><td>$${fmt(r.lo)}${r.hi?' – $'+fmt(r.hi):'+'}</td><td class="n">${r.brTax?'$'+fmt(Math.round(r.brTax)):'–'}</td></tr>`).join('')+'</tbody>';
  }

  /* ==================== 8. POLITICS TAB (STATE/COUNTY PVI, SORTING, CORRELATION SCATTER) ==================== */
  let POL_READY=false;
  const polSt={lv:'st',m:'pvi',csort:'swing',smode:'pop',x:'ba',y:'pvi',hl:false};
  const POL_TRAITS={
    ba:{l:'Bachelor’s degree or more (25+)',v:(S,Hm,C)=>d3.sum(S.slice(39,45))?(S[43]+S[44])/d3.sum(S.slice(39,45))*100:null,f:v=>v.toFixed(1)+'%',ax:v=>v+'%'},
    dens:{l:'Population density (people / sq. mi., log)',log:1,v:(S,Hm,C,f)=>H&&H.area&&H.area[f]?(S[0]+S[1])/H.area[f]:null,f:v=>fmt(Math.round(v))+'/sq mi',ax:v=>d3.format('~s')(v)},
    inc:{l:'Median household income ($)',v:(S)=>S[61],f:fmtD,ax:v=>'$'+Math.round(v/1000)+'k'},
    val:{l:'Median home value ($)',log:1,v:(S,Hm)=>Hm?Hm[28]:null,f:v=>'$'+fmt(Math.round(v/1000))+'k',ax:v=>'$'+Math.round(v/1000)+'k'},
    rent:{l:'Median monthly rent ($)',v:(S,Hm)=>Hm?Hm[37]:null,f:fmtD,ax:v=>'$'+fmt(v)},
    wfh:{l:'Worked from home (%)',v:(S,Hm,C)=>C&&C[0]?C[3]/C[0]*100:null,f:v=>v.toFixed(1)+'%',ax:v=>v+'%'},
    tr:{l:'Public transit to work (%)',v:(S,Hm,C)=>C&&C[0]?C[2]/C[0]*100:null,f:v=>v.toFixed(1)+'%',ax:v=>v+'%'},
    nocar:{l:'Households with no car (%)',v:(S,Hm)=>{if(!Hm)return null;const t=d3.sum(Hm.slice(66,70));return t?Hm[66]/t*100:null},f:v=>v.toFixed(1)+'%',ax:v=>v+'%'},
    age:{l:'Median age (years)',v:(S)=>S[38],f:v=>v.toFixed(1)+' yrs',ax:v=>v+''},
    wh:{l:'White (non-Hispanic) share (%)',v:(S)=>{const t=d3.sum(S.slice(62,68));return t?S[62]/t*100:null},f:v=>v.toFixed(1)+'%',ax:v=>v+'%'},
    hi:{l:'Hispanic or Latino share (%)',v:(S)=>{const t=d3.sum(S.slice(62,68));return t?S[64]/t*100:null},f:v=>v.toFixed(1)+'%',ax:v=>v+'%'},
    own:{l:'Homeownership rate (%)',v:(S,Hm)=>Hm&&(Hm[16]+Hm[17])?Hm[16]/(Hm[16]+Hm[17])*100:null,f:v=>v.toFixed(1)+'%',ax:v=>v+'%'}
  };

  function loadPolTab(){
    if(POL_READY){drawPolAll();return}
    $('polSub').innerHTML='<div class="skel" style="width:65%;height:16px"></div>';
    Promise.all([
      loadPolData(),
      IRS?Promise.resolve(IRS):J('irs.json').then(d=>(IRS=d)),
      SOC?Promise.resolve(SOC):J('social_cty.json').then(d=>{SOC=d;SOC.ix=Object.fromEntries(d.f.map((f,i)=>[f,i]));return d}),
      HOC?Promise.resolve(HOC):J('home_cty.json').then(d=>{HOC=d;HOC.ix=Object.fromEntries(d.f.map((f,i)=>[f,i]));return d}),
      COC?Promise.resolve(COC):J('commute_cty.json').then(d=>{COC=d;COC.ix=Object.fromEntries(d.f.map((f,i)=>[f,i]));return d})
    ]).then(()=>{
      POL_READY=true;
      setupPolTab();
      drawPolAll();
    }).catch(err=>{console.error(err);$('polSub').textContent='The politics data couldn’t be loaded.'});
  }

  function setupPolTab(){
    if($('polSt').options.length)return;
    $('polSt').innerHTML=F.states.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
    $('polSt').onchange=e=>{st.s=+e.target.value;save();drawPolAll()};
    $('polLv').onclick=e=>{const b=e.target.closest('button');if(!b)return;polSt.lv=b.dataset.v;drawPolPvi()};
    $('polM').onclick=e=>{const b=e.target.closest('button');if(!b)return;polSt.m=b.dataset.v;drawPolPvi()};
    $('polCSort').onchange=e=>{polSt.csort=e.target.value;drawPolPvi()};
    $('polSortMode').onclick=e=>{const b=e.target.closest('button');if(!b)return;polSt.smode=b.dataset.v;drawPolSort()};
    $('polX').innerHTML=Object.entries(POL_TRAITS).map(([k,v])=>`<option value="${k}">${v.l}</option>`).join('');
    $('polX').value=polSt.x;
    $('polX').onchange=e=>{polSt.x=e.target.value;drawPolScatter()};
    $('polY').onclick=e=>{const b=e.target.closest('button');if(!b)return;polSt.y=b.dataset.v;drawPolScatter()};
    $('polHlSt').onchange=e=>{polSt.hl=e.target.checked;drawPolScatter()};
  }

  function drawPolAll(){
    if(!POL_READY||$('tabPol').hidden)return;
    drawPolPvi();drawPolSort();drawPolScatter();
  }

  function drawPolPvi(){
    const s=st.s, name=F.states[s], lv=polSt.lv, m=polSt.m;
    $('polSt').value=s;$('polCSortW').hidden=lv!=='cty';
    for(const b of $('polLv').children)b.setAttribute('aria-pressed',b.dataset.v===lv);
    for(const b of $('polM').children)b.setAttribute('aria-pressed',b.dataset.v===m);
    const sv=POL.s[s], sh=sv[1]-sv[2], evD=sv[5]-sv[4];
    const rkP=d3.range(51).sort((a,b)=>POL.s[b][0]-POL.s[a][0]);
    $('polH').textContent=lv==='st'?`Partisan Voting Index (PVI): ${name} (${fmtPvi(sv[0])})`:`County Partisan Voting Index (3,104 counties)`;
    $('polSub').textContent=`${name} ${Math.abs(sv[0])<.5?'votes about like the country as a whole':`votes about ${Math.max(1,Math.round(Math.abs(sv[0])))} point${Math.round(Math.abs(sv[0]))>1?'s':''} more ${sv[0]>0?'Republican':'Democratic'} than the country as a whole`} (${fmtPvi(sv[0])}). That is its lean, not its result: its margin was ${fmtMar(sv[1])} in 2024 and ${fmtMar(sv[2])} in 2020. R is Republican, D is Democratic.`;
    $('polTiles').innerHTML=[
      [fmtPvi(sv[0]),`${name}’s lean compared with the U.S.`,`exact: ${sv[0]>=0?'R+':'D+'}${Math.abs(sv[0]).toFixed(1)}`],
      [fmtMar(sv[1]),'2024 Presidential margin',`${fmt(sv[3])} total votes`],
      [`${sh>=0?'R+':'D+'}${Math.abs(sh).toFixed(1)} pts`,'2020 → 2024 shift',`2020 margin: ${fmtMar(sv[2])}`],
      [`${sv[4]} → ${sv[5]}`,'Electoral votes, now and projected for 2030',evD===0?'no projected change':`${evD>0?'+':'−'}${Math.abs(evD)} seat${Math.abs(evD)===1?'':'s'} from migration`]
    ].map(([v,l,mt])=>`<div class="tile"><b>${v}</b><span>${l}</span><span class="m">${mt}</span></div>`).join('');

    const valOf=arr=>m==='pvi'?arr[0]:m==='m24'?arr[1]:arr[1]-arr[2];
    const lim=m==='pvi'?25:m==='m24'?45:12;
    const fV=v=>m==='pvi'?fmtPvi(v):m==='m24'?fmtMar(v):(v>=0?'R+':'D+')+Math.abs(v).toFixed(1)+' pts';
    ramp('polRamp',[css('--blue'),css('--mid'),css('--red')],`D+${lim}+`,`R+${lim}+`);

    if(lv==='st'){
      const pick=i=>{st.s=i;save();drawPolAll()};
      mapSvg('polMap',i=>pviCol(valOf(POL.s[i]),lim),i=>{const x=POL.s[i], dx=x[1]-x[2];return`<b>${F.states[i]}</b> · <b>PVI ${fmtPvi(x[0])}</b><br>2024: ${fmtMar(x[1])} · 2020: ${fmtMar(x[2])}<br>Shift: ${dx>=0?'R+':'D+'}${Math.abs(dx).toFixed(1)} pts · 2030 EV: ${x[4]}→${x[5]}`},pick);
      const rows=d3.range(51).sort((a,b)=>valOf(POL.s[b])-valOf(POL.s[a]));
      $('polTbl').innerHTML=`<thead><tr><th>#</th><th>State</th><th class="n">PVI</th><th class="n">2024</th><th class="n">Shift</th></tr></thead><tbody>`+
        rows.map((i,k)=>{const x=POL.s[i], dx=x[1]-x[2];return`<tr data-s="${i}"${i===s?' style="font-weight:700;background:var(--mid)"':''}><td>${k+1}</td><td>${F.states[i]}</td><td class="n" style="color:${x[0]>0.5?'var(--red)':x[0]<-0.5?'var(--blue)':'var(--mute)'};font-weight:600">${fmtPvi(x[0])}</td><td class="n">${fmtMar(x[1])}</td><td class="n">${dx>=0?'R+':'D+'}${Math.abs(dx).toFixed(1)}</td></tr>`}).join('')+'</tbody>';
      $('polTbl').onclick=e=>{const tr=e.target.closest('tr[data-s]');if(tr)pick(+tr.dataset.s)};
    } else {
      const svg=d3.select('#polMap').attr('viewBox','0 0 960 580');svg.selectAll('*').remove();
      const sf=SFIPS[s];
      svg.append('g').selectAll('path').data(H.paths).join('path').attr('d',p=>p.d)
        .attr('fill',p=>{const i=POL.ix[p.id];return i==null?css('--grid'):pviCol(valOf(POL.c[i]),lim)})
        .attr('stroke',css('--surface')).attr('stroke-width',.2).style('cursor','pointer')
        .on('mousemove',(e,p)=>{const i=POL.ix[p.id], x=i!=null?POL.c[i]:null;
          showTip(e,`<b>${p.name}, ${sAb(p.id)}</b>`+(x?` · <b>PVI ${fmtPvi(x[0])}</b><br>2024: ${fmtMar(x[1])} (${fmt(x[3])} votes)<br>2020: ${fmtMar(x[2])} · Shift: ${x[1]-x[2]>=0?'R+':'D+'}${Math.abs(x[1]-x[2]).toFixed(1)} pts<br><span class="m">Click to open county profile</span>`:'<br><span class="m">No matching 2020–24 county borders</span>'));
          d3.select(e.currentTarget).attr('stroke',css('--ink')).attr('stroke-width',1.2).raise()})
        .on('mouseleave',e=>{hideTip();d3.select(e.currentTarget).attr('stroke',css('--surface')).attr('stroke-width',.2)})
        .on('click',(e,p)=>{showTab('soc');setTimeout(()=>soGo('st','c:'+p.id),200)});
      svg.append('g').selectAll('path').data(paths).join('path').attr('d',p=>p.d).attr('fill','none').attr('stroke',p=>p.i===s?css('--ink'):css('--ink')).attr('stroke-width',p=>p.i===s?1.8:.55).attr('stroke-opacity',p=>p.i===s?1:.45).style('pointer-events','none');
      // Build county rows
      const pName=Object.fromEntries(H.paths.map(p=>[p.id,`${p.name}, ${sAb(p.id)}`]));
      let crows=POL.cf.map((f,i)=>({f,nm:pName[f]||f,x:POL.c[i],v:valOf(POL.c[i])}));
      if(polSt.csort==='st')crows=crows.filter(r=>r.f.startsWith(sf)).sort((a,b)=>b.v-a.v);
      else if(polSt.csort==='swing')crows=crows.filter(r=>r.x[3]>=10000).sort((a,b)=>Math.abs(a.x[0])-Math.abs(b.x[0])).slice(0,80);
      else if(polSt.csort==='dem')crows=crows.sort((a,b)=>a.v-b.v).slice(0,80);
      else crows=crows.sort((a,b)=>b.v-a.v).slice(0,80);
      $('polTbl').innerHTML=`<thead><tr><th>#</th><th>County</th><th class="n">PVI</th><th class="n">2024</th><th class="n">Shift</th></tr></thead><tbody>`+
        (crows.length?crows.map((r,k)=>{const dx=r.x[1]-r.x[2];return`<tr data-c="${r.f}" style="cursor:pointer"><td>${k+1}</td><td>${r.nm}</td><td class="n" style="color:${r.x[0]>0.5?'var(--red)':r.x[0]<-0.5?'var(--blue)':'var(--mute)'};font-weight:600">${fmtPvi(r.x[0])}</td><td class="n">${fmtMar(r.x[1])}</td><td class="n">${dx>=0?'R+':'D+'}${Math.abs(dx).toFixed(1)}</td></tr>`}).join(''):'<tr><td colspan="5" style="text-align:center;color:var(--mute);padding:16px">No county borders for this state.</td></tr>')+'</tbody>';
      $('polTbl').onclick=e=>{const tr=e.target.closest('tr[data-c]');if(tr){showTab('soc');setTimeout(()=>soGo('st','c:'+tr.dataset.c),200)}};
    }
  }

  function drawPolSort(){
    if(!POL||!F||!IRS)return;
    const mode=polSt.smode;
    for(const b of $('polSortMode').children)b.setAttribute('aria-pressed',b.dataset.v===mode);
    const TIERS=[
      {k:'sb',l:'Strong Blue (D+10+)',c:'--blue',ok:p=>p<=-9.5},
      {k:'lb',l:'Lean Blue (D+1–D+9)',c:'--s1',ok:p=>p>-9.5&&p<=-0.5},
      {k:'sw',l:'Swing (EVEN)',c:'--s7',ok:p=>Math.abs(p)<0.5},
      {k:'lr',l:'Lean Red (R+1–R+9)',c:'--s2',ok:p=>p>=0.5&&p<9.5},
      {k:'sr',l:'Strong Red (R+10+)',c:'--red',ok:p=>p>=9.5}
    ];
    const stTier=d3.range(51).map(i=>TIERS.findIndex(t=>t.ok(POL.s[i][0])));

    // Summary stats across 2019-2024 (Census moves), 2023-24 (IRS AGI), 2030 EV shift
    const ys5=F.yl.slice(-5);
    let redPop=0, bluePop=0;
    for(const y of ys5)for(const [c,o,e] of F.years[y].f){
      if(o<51){
        if(POL.s[c][1]>0)redPop+=e;else bluePop+=e;
        if(POL.s[o][1]>0)redPop-=e;else bluePop-=e;
      }
    }
    redPop/=ys5.length; bluePop/=ys5.length;
    const ik=IRS.y.length-1;
    let redAgi=0, blueAgi=0;
    for(let i=0;i<51;i++){const net=IRS.s[i].in_agi[ik]-IRS.s[i].out_agi[ik];if(POL.s[i][1]>0)redAgi+=net;else blueAgi+=net}
    const redEvShift=d3.sum(d3.range(51),i=>POL.s[i][1]>0?(POL.s[i][5]-POL.s[i][4]):0);

    $('polSortTiles').innerHTML=[
      [`${redPop>=0?'+':'−'}${fmt(Math.round(Math.abs(redPop)))} / yr`,'Net moves into 2024 Red states','2019–24 annual average (Census)'],
      [`${bluePop>=0?'+':'−'}${fmt(Math.round(Math.abs(bluePop)))} / yr`,'Net moves into 2024 Blue states','2019–24 annual average (Census)'],
      [fmtB(redAgi),'Net income moving into 2024 Red states',`Blue states: ${fmtB(blueAgi)} (2023–24)`],
      [`${redEvShift>=0?'+':'−'}${Math.abs(redEvShift)}`,'Electoral votes Red states would gain in 2030','based on 2020–25 Census population trend']
    ].map(([v,l,mt])=>`<div class="tile"><b>${v}</b><span>${l}</span><span class="m">${mt}</span></div>`).join('');

    const W=Math.max(320,$('polSortChart').clientWidth||900);
    const svg=d3.select('#polSortChart');svg.selectAll('*').remove();

    if(mode==='ev'){
      $('polSortLeg').innerHTML=`<span><span class="sw" style="background:${css('--red')}"></span>2024 Red state</span><span><span class="sw" style="background:${css('--blue')}"></span>2024 Blue state</span>`;
      const ch=d3.range(51).map(i=>({i,n:F.states[i],d:POL.s[i][5]-POL.s[i][4],e24:POL.s[i][4],e30:POL.s[i][5],pvi:POL.s[i][0],m24:POL.s[i][1]})).filter(x=>x.d!==0).sort((a,b)=>b.d-a.d||a.n.localeCompare(b.n));
      const rh=26, Hh=ch.length*rh+34, lw=130, x=d3.scaleLinear().domain([-5,5]).range([lw,W-50]);
      svg.attr('viewBox',`0 0 ${W} ${Hh}`);
      svg.append('line').attr('x1',x(0)).attr('x2',x(0)).attr('y1',6).attr('y2',Hh-22).attr('stroke',css('--ink')).attr('stroke-width',1.2);
      ch.forEach((r,k)=>{
        const yy=8+k*rh, col=r.m24>0?css('--red'):css('--blue');
        svg.append('text').attr('x',lw-8).attr('y',yy+16).attr('text-anchor','end').attr('font-size',12.5).attr('fill',css('--ink')).text(r.n);
        svg.append('rect').attr('x',r.d>0?x(0):x(r.d)).attr('y',yy+4).attr('width',Math.abs(x(r.d)-x(0))).attr('height',rh-8).attr('rx',3).attr('fill',col).attr('opacity',.85)
          .on('mousemove',e=>showTip(e,`<b>${r.n}</b> (PVI ${fmtPvi(r.pvi)})<br>Projected 2030 Electoral Votes: <b>${r.e24} → ${r.e30} (${r.d>0?'+':'−'}${Math.abs(r.d)})</b>`)).on('mouseleave',hideTip);
        svg.append('text').attr('x',r.d>0?x(r.d)+6:x(r.d)-6).attr('y',yy+16).attr('text-anchor',r.d>0?'start':'end').attr('font-size',12).attr('font-weight',650).attr('fill',col).text(`${r.d>0?'+':'−'}${Math.abs(r.d)} (${r.e30})`);
      });
      svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-20})`).call(d3.axisBottom(x).ticks(8).tickFormat(v=>(v>0?'+':'')+v));
    } else {
      $('polSortLeg').innerHTML=TIERS.map(t=>`<span><span class="sw" style="background:${css(t.c)}"></span>${t.l}</span>`).join('');
      const isPop=mode==='pop';
      const labels=isPop?F.yl:IRS.y;
      const series=TIERS.map((t,ti)=>({
        t, d:labels.map((yl,k)=>{
          let net=0;
          if(isPop){
            for(const [c,o,e] of F.years[yl].f){if(o<51){if(stTier[c]===ti)net+=e;if(stTier[o]===ti)net-=e}}
          } else {
            for(let i=0;i<51;i++)if(stTier[i]===ti)net+=(IRS.s[i].in_agi[k]-IRS.s[i].out_agi[k])/1e6;
          }
          return{k,yl,v:net};
        })
      }));
      const Hh=260, mg={l:62,r:34,t:12,b:28};
      const x=d3.scaleLinear().domain([0,labels.length-1]).range([mg.l,W-mg.r]);
      const allV=series.flatMap(s=>s.d.map(q=>q.v));
      const lim=Math.max(Math.abs(d3.min(allV)),Math.abs(d3.max(allV)))*1.12||1;
      const y=d3.scaleLinear().domain([-lim,lim]).nice().range([Hh-mg.b,mg.t]);
      svg.attr('viewBox',`0 0 ${W} ${Hh}`);
      svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
      svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(v=>isPop?(v>0?'+':v<0?'−':'')+d3.format('~s')(Math.abs(v)):(v>0?'+':v<0?'−':'')+'$'+Math.abs(v).toFixed(0)+'B').tickSize(0)).call(g=>g.select('path').remove());
      const step=Math.max(1,Math.ceil(labels.length/8));
      svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).tickValues(d3.range(0,labels.length,step)).tickFormat(k=>labels[k]));
      svg.append('line').attr('x1',mg.l).attr('x2',W-mg.r).attr('y1',y(0)).attr('y2',y(0)).attr('stroke',css('--ink')).attr('stroke-width',1);
      for(const s of series){
        svg.append('path').datum(s.d).attr('fill','none').attr('stroke',css(s.t.c)).attr('stroke-width',2.3).attr('d',d3.line().x(d=>x(d.k)).y(d=>y(d.v)));
      }
      const cross=svg.append('line').attr('y1',mg.t).attr('y2',Hh-mg.b).attr('stroke',css('--ink')).attr('opacity',0);
      svg.append('rect').attr('x',mg.l).attr('y',mg.t).attr('width',W-mg.l-mg.r).attr('height',Hh-mg.t-mg.b).attr('fill','transparent')
        .on('mousemove',e=>{const [px]=d3.pointer(e),k=Math.max(0,Math.min(labels.length-1,Math.round(x.invert(px))));
          cross.attr('x1',x(k)).attr('x2',x(k)).attr('opacity',.5);
          showTip(e,`<b>${labels[k]}</b><br>`+series.map(s=>{const v=s.d[k].v;return`<span class="sw" style="background:${css(s.t.c)}"></span>${s.t.l}: <b>${isPop?(v>=0?'+':'−')+fmt(Math.round(Math.abs(v))):fmtB(v*1e6)}</b>`}).join('<br>'))})
        .on('mouseleave',()=>{cross.attr('opacity',0);hideTip()});
    }
  }

  function drawPolScatter(){
    if(!POL||!SOC||!HOC||!COC||!H)return;
    for(const b of $('polY').children)b.setAttribute('aria-pressed',b.dataset.v===polSt.y);
    $('polHlStL').textContent=`Highlight ${F.states[st.s]}`;
    const tr=POL_TRAITS[polSt.x]||POL_TRAITS.ba, isShift=polSt.y==='sh', sf=SFIPS[st.s];
    const pName=Object.fromEntries(H.paths.map(p=>[p.id,`${p.name}, ${sAb(p.id)}`]));
    const pts=[];
    for(let i=0;i<POL.cf.length;i++){
      const f=POL.cf[i], si=SOC.ix[f], hi=HOC.ix[f], ci=COC.ix[f];
      if(si==null)continue;
      const S=SOC.s[si], Hm=hi!=null?HOC.s[hi]:null, C=ci!=null?COC.s[ci]:null;
      const xv=tr.v(S,Hm,C,f), p=POL.c[i], yv=isShift?(p[1]-p[2]):p[0], pop=S[0]+S[1];
      if(xv==null||!isFinite(xv)||(tr.log&&xv<=0)||!pop)continue;
      pts.push({f,nm:pName[f]||f,x:xv,xM:tr.log?Math.log10(xv):xv,y:yv,pvi:p[0],m24:p[1],m20:p[2],pop,inSt:f.startsWith(sf)});
    }
    // Pearson r (unweighted & pop-weighted)
    const corr=(arr,wFn)=>{
      const W=d3.sum(arr,wFn), mx=d3.sum(arr,d=>wFn(d)*d.xM)/W, my=d3.sum(arr,d=>wFn(d)*d.y)/W;
      const num=d3.sum(arr,d=>wFn(d)*(d.xM-mx)*(d.y-my)), dx=d3.sum(arr,d=>wFn(d)*(d.xM-mx)**2), dy=d3.sum(arr,d=>wFn(d)*(d.y-my)**2);
      return dx&&dy?num/Math.sqrt(dx*dy):0;
    };
    const rUnw=corr(pts,()=>1), rPop=corr(pts,d=>d.pop);
    const ra=Math.abs(rUnw);$('polCorr').textContent=ra<.1?`Almost no link (correlation ${rUnw.toFixed(2)})`:`Higher = ${isShift?'moved ':''}more ${rUnw>0?'Republican':'Democratic'} · ${ra<.3?'weak':ra<.5?'moderate':'strong'} link (correlation ${rUnw.toFixed(2).replace('-','−')})`;$('polCorr').title=`0 is no link, 1 or −1 a perfect one. Counting big counties for more: ${rPop.toFixed(2)}`;

    const W=Math.max(320,$('polSc').clientWidth||900), Hh=390, mg={t:16,r:20,b:40,l:56};
    const xExt=d3.extent(pts,d=>d.x);
    const x=tr.log?d3.scaleLog().domain([Math.max(1,xExt[0]),xExt[1]]).nice().range([mg.l,W-mg.r]):d3.scaleLinear().domain([d3.quantile(pts.map(d=>d.x).sort(d3.ascending),.005),d3.quantile(pts.map(d=>d.x).sort(d3.ascending),.995)]).nice().range([mg.l,W-mg.r]);
    const yLim=isShift?18:45;
    const y=d3.scaleLinear().domain([-yLim,yLim]).range([Hh-mg.b,mg.t]);
    const rSc=d3.scaleSqrt().domain([0,1e7]).range([1.5,16]);

    const svg=d3.select('#polSc').attr('viewBox',`0 0 ${W} ${Hh}`);svg.selectAll('*').remove();
    svg.append('g').attr('class','gl').attr('transform',`translate(0,${Hh-mg.b})`).call(d3.axisBottom(x).ticks(6).tickSize(-(Hh-mg.t-mg.b)).tickFormat(''));
    svg.append('g').attr('class','gl').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W-mg.l-mg.r)).tickFormat(''));
    svg.append('line').attr('x1',mg.l).attr('x2',W-mg.r).attr('y1',y(0)).attr('y2',y(0)).attr('stroke',css('--ink')).attr('stroke-dasharray','4 3').attr('opacity',.65);

    const hl=polSt.hl;
    svg.append('g').selectAll('circle').data(pts.slice().sort((a,b)=>(hl?(a.inSt-b.inSt):0)||b.pop-a.pop)).join('circle')
      .attr('cx',d=>Math.max(mg.l,Math.min(W-mg.r,x(d.x)))).attr('cy',d=>Math.max(mg.t,Math.min(Hh-mg.b,y(d.y))))
      .attr('r',d=>rSc(d.pop)).attr('fill',d=>pviCol(d.pvi,25))
      .attr('fill-opacity',d=>hl?(d.inSt?.88:.1):.58)
      .attr('stroke',d=>hl&&d.inSt?css('--ink'):css('--surface')).attr('stroke-width',d=>hl&&d.inSt?.9:.3).style('cursor','pointer')
      .on('mousemove',(e,d)=>showTip(e,`<b>${d.nm}</b> · <b>PVI ${fmtPvi(d.pvi)}</b><br>${tr.l}: <b>${tr.f(d.x)}</b><br>2024: ${fmtMar(d.m24)} · Shift: ${d.m24-d.m20>=0?'R+':'D+'}${Math.abs(d.m24-d.m20).toFixed(1)} pts<br>Pop: ${fmt(d.pop)} <span class="m">· Click to inspect</span>`))
      .on('mouseleave',hideTip)
      .on('click',(e,d)=>{showTab('soc');setTimeout(()=>soGo('st','c:'+d.f),200)});

    const logTicks=tr.log?(polSt.x==='dens'?[1,10,100,1000,10000,100000]:[100000,200000,400000,800000,1500000]).filter(v=>v>=x.domain()[0]&&v<=x.domain()[1]):null;
    svg.append('g').attr('class','axis').attr('transform',`translate(0,${Hh-mg.b})`).call(logTicks?d3.axisBottom(x).tickValues(logTicks).tickFormat(tr.ax):d3.axisBottom(x).ticks(6).tickFormat(tr.ax));
    svg.append('g').attr('class','axis').attr('transform',`translate(${mg.l},0)`).call(d3.axisLeft(y).ticks(6).tickFormat(v=>v===0?'EVEN':(v>0?'R+':'D+')+Math.abs(v)));
    svg.append('text').attr('x',W-mg.r).attr('y',Hh-6).attr('text-anchor','end').attr('font-size',12).attr('fill',css('--mute')).text(tr.l+' →');
    svg.append('text').attr('x',mg.l+6).attr('y',mg.t+12).attr('font-size',11.5).attr('fill',css('--red')).text(isShift?'↑ Shifted more Republican (2020→2024)':'↑ More Republican (R+ PVI)');
    svg.append('text').attr('x',mg.l+6).attr('y',Hh-mg.b-6).attr('font-size',11.5).attr('fill',css('--blue')).text(isShift?'↓ Shifted more Democratic (2020→2024)':'↓ More Democratic (D+ PVI)');
  }

  /* ==================== HOOKS INTO INDEX.HTML ==================== */
  window.onInitReady=function(){
    buildSearchIndex();
    setupSearch();
  };
  window.onAllDraw=function(){
    if(IRS&&!$('tabMoves').hidden)drawIRS();
    if(HL&&!$('tabHealth').hidden)drawHealth();
    if(POL_READY&&!$('tabPol').hidden)drawPolAll();
  };
  window.onStateChange=function(s){
    if(IRS&&!$('tabMoves').hidden)drawIRS();
    if(HL&&!$('tabHealth').hidden)drawHealth();
    if(POL_READY&&!$('tabPol').hidden)drawPolAll();
  };
  window.onTabChange=function(t){
    if(t==='moves')loadIRS();
    if(t==='econ')loadEconExtras();
    if(t==='home')loadCommute();
    if(t==='health')loadHealth(false);
    if(t==='pol')loadPolTab();
    if(t==='cmp')ensureAllDatasets();
  };
  addEventListener('resize',()=>{
    clearTimeout(window._rext);
    window._rext=setTimeout(()=>{
      if(IRS&&!$('tabMoves').hidden)drawIRS();
      if(CO&&!$('tabHome').hidden)drawCommute();
      if(HL&&!$('tabHealth').hidden)drawHealth();
      if(E&&!$('tabEcon').hidden&&es.indv==='bub'&&bubCtx)renderBubbles(false);
      if(PR&&!$('tabEcon').hidden)drawPrices();
      if(WL&&!$('tabEcon').hidden)drawWealth();
      if(POL_READY&&!$('tabPol').hidden)drawPolAll();
    },180);
  });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>{
    if(IRS&&!$('tabMoves').hidden)drawIRS();
    if(CO&&!$('tabHome').hidden)drawCommute();
    if(HL&&!$('tabHealth').hidden)drawHealth();
    if(E&&!$('tabEcon').hidden&&es.indv==='bub'&&bubCtx)renderBubbles(false);
    if(PR&&!$('tabEcon').hidden)drawPrices();
    if(WL&&!$('tabEcon').hidden)drawWealth();
    if(POL_READY&&!$('tabPol').hidden)drawPolAll();
    if(CMP_READY&&!$('tabCmp').hidden)drawMatcher();
  });

  // In case F was already initialized before extras.js loaded
  if(typeof F!=='undefined'&&F)window.onInitReady();
})();
