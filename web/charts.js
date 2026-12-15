(function(root) {
  'use strict';
  const NS='http://www.w3.org/2000/svg', palette=['#3b73ed','#1ca8a0','#f2a93b','#8b6bd6','#e27468','#58a9d4','#8d9bad'];
  const format=new Intl.NumberFormat('es-PE');
  function node(tag,attrs={},text) {const el=document.createElementNS(NS,tag);for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);if(text!==undefined)el.textContent=text;return el;}
  function container(id,label,height=280) {const target=document.getElementById(id);target.classList.remove('donut-chart');target.replaceChildren();const svg=node('svg',{viewBox:`0 0 720 ${height}`,role:'group','aria-label':label});target.append(svg);return svg;}
  function empty(id) {const target=document.getElementById(id);target.classList.remove('donut-chart');target.replaceChildren();const text=document.createElement('div');text.className='chart-empty';text.textContent='Sin datos para esta selección';target.append(text);}
  function interactive(group,label,action) {group.append(node('title',{},label));if(action){group.setAttribute('role','button');group.setAttribute('tabindex','0');group.setAttribute('aria-label',label);group.addEventListener('click',action);group.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();action();}});}}
  function bars(id,rows,{limit=8,onSelect,colors=false}={}) {
    if (!rows.length) return empty(id);
    const values=rows.slice(0,limit),svg=container(id,'Investigaciones por categoría',values.length*47+8),max=Math.max(1,...values.map(r=>r.count));
    values.forEach((row,i)=>{const group=node('g',{'class':'chart-choice'}),y=i*47+8;
      group.append(node('text',{x:0,y:y+12,'class':'chart-label'},row.label.length>55?row.label.slice(0,52)+'…':row.label),node('text',{x:710,y:y+12,'text-anchor':'end','class':'chart-value'},format.format(row.count)),node('rect',{x:0,y:y+22,width:720,height:8,rx:4,fill:'#edf1f7'}),node('rect',{x:0,y:y+22,width:Math.max(2,row.count/max*720),height:8,rx:4,fill:row.color||(row.value==='__unknown'?'#a7b1c1':palette[colors?i%palette.length:0]),'class':'chart-bar',style:`--delay:${i*25}ms`}));
      interactive(group,`${row.label}: ${format.format(row.count)}`,onSelect?()=>onSelect(row):null);svg.append(group);
    });
  }
  function donut(id,rows,{center,onSelect}={}) {
    const values=rows.filter(r=>r.count>0);if(!values.length)return empty(id);
    const target=document.getElementById(id),total=values.reduce((n,r)=>n+r.count,0),radius=88,circumference=2*Math.PI*radius;
    target.replaceChildren();target.classList.add('donut-chart');
    const svg=node('svg',{viewBox:'0 0 240 240',role:'img','aria-label':`Distribución: ${format.format(total)} investigaciones`}),legend=document.createElement('div');legend.className='donut-legend';
    svg.append(node('circle',{cx:120,cy:120,r:radius,fill:'none',stroke:'#edf2f8','stroke-width':24}));
    let offset=0;
    values.forEach((row,i)=>{const color=row.color||(row.value==='__unknown'?'#a7b1c1':palette[i%palette.length]),fraction=row.count/total,group=node('g',{'class':'chart-choice'});
      group.append(node('circle',{cx:120,cy:120,r:radius,fill:'none',stroke:color,'stroke-width':24,'stroke-dasharray':`${fraction*circumference} ${circumference}`,'stroke-dashoffset':-offset,transform:'rotate(-90 120 120)'}),node('title',{},`${row.label}: ${format.format(row.count)}`));offset+=fraction*circumference;
      if(onSelect){group.style.cursor='pointer';group.addEventListener('click',()=>onSelect(row));}svg.append(group);
      const item=document.createElement(onSelect?'button':'div');item.className='legend-item';item.title=`${row.label} · ${(fraction*100).toFixed(1)} %`;
      if(onSelect){item.type='button';item.setAttribute('aria-label',`Filtrar por ${row.label}: ${format.format(row.count)}`);item.addEventListener('click',()=>onSelect(row));}
      const dot=document.createElement('span'),label=document.createElement('span'),count=document.createElement('strong');dot.className='legend-dot';dot.style.setProperty('--legend-color',color);dot.setAttribute('aria-hidden','true');label.className='legend-label';label.textContent=row.label;count.className='legend-count';count.textContent=format.format(row.count);item.append(dot,label,count);legend.append(item);
    });
    svg.append(node('text',{x:120,y:121,'text-anchor':'middle','class':'donut-value'},format.format(total)),node('text',{x:120,y:143,'text-anchor':'middle','class':'donut-caption'},center||'Investigaciones'));target.append(svg,legend);
  }
  function trend(id,series,{onSelect}={}) {
    const labels=[...new Set(series.flatMap(s=>s.rows.map(r=>r.label)))].sort();if(!labels.length)return empty(id);
    const svg=container(id,'Evolución de publicaciones',300),left=46,top=25,width=650,height=212,max=Math.max(1,...series.flatMap(s=>s.rows.map(r=>r.count)));
    const x=i=>left+(labels.length===1?width/2:i*width/(labels.length-1)),y=n=>top+height-n/max*height;
    for(let i=0;i<=4;i++){const n=max*i/4;svg.append(node('line',{x1:left,y1:y(n),x2:left+width,y2:y(n),stroke:'#e7ecf3','stroke-dasharray':'4 5'}),node('text',{x:left-10,y:y(n)+4,'text-anchor':'end','class':'axis-label'},format.format(Math.round(n))));}
    const maxTicks=labels[0].length>7?4:labels[0].length>4?5:7,ticks=new Set(Array.from({length:Math.min(maxTicks,labels.length)},(_,i)=>Math.round(i*(labels.length-1)/Math.max(1,Math.min(maxTicks,labels.length)-1))));
    labels.forEach((label,i)=>{if(ticks.has(i))svg.append(node('text',{x:x(i),y:height+top+24,'text-anchor':'middle','class':'axis-label'},label));});
    series.forEach((s,index)=>{const counts=new Map(s.rows.map(r=>[r.label,r.count])),points=labels.map((label,i)=>[x(i),y(counts.get(label)||0)]),color=s.color||palette[index%palette.length];
      if(series.length===1)svg.append(node('path',{d:`M${left},${y(0)} L${points.map(p=>p.join(',')).join(' L')} L${left+width},${y(0)} Z`,fill:color,opacity:'.08'}));
      svg.append(node('polyline',{points:points.map(p=>p.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':3,'stroke-linejoin':'round','stroke-linecap':'round',pathLength:1,'class':'trend-line'}));
      labels.forEach((label,i)=>{const count=counts.get(label)||0,group=node('g',{'class':'chart-choice'});group.append(node('circle',{cx:x(i),cy:y(count),r:4,fill:color,stroke:'#fff','stroke-width':2}));interactive(group,`${s.label} · ${label}: ${count}`,onSelect?()=>onSelect(label):null);svg.append(group);});
      svg.append(node('circle',{cx:75+index*210,cy:287,r:4,fill:color}),node('text',{x:87+index*210,y:291,'class':'chart-label'},s.label));
    });
  }
  function heatmap(id,records,areas,{onSelect}={}) {
    const years=[...new Set(records.map(r=>r.anio).filter(Boolean))].sort((a,b)=>a-b).slice(-12);if(!years.length)return empty(id);
    const entries=Object.entries(areas),svg=container(id,'Mapa de áreas por año',270),width=430/years.length,counts=new Map();
    for(const r of records)for(const code of r.area_codes||[])counts.set(code+':'+r.anio,(counts.get(code+':'+r.anio)||0)+1);
    const max=Math.max(1,...counts.values());years.forEach((year,i)=>svg.append(node('text',{x:277+i*width+width/2,y:23,'text-anchor':'middle','class':'axis-label'},year)));
    entries.forEach(([code,label],i)=>{const y=40+i*36;svg.append(node('text',{x:0,y:y+20,'class':'chart-label'},label.length>34?label.slice(0,32)+'…':label));years.forEach((year,j)=>{const count=counts.get(code+':'+year)||0,group=node('g',{'class':'chart-choice'});group.append(node('rect',{x:277+j*width,y,width:width-5,height:28,rx:4,fill:'#3b73ed',opacity:count?0.15+0.85*count/max:0.045}));interactive(group,`${label} · ${year}: ${count}`,onSelect?()=>onSelect(code,year):null);svg.append(group);});});
  }
  function stacked(id,rows,segments,{onSelect}={}) {
    if(!rows.length)return empty(id);const visible=rows.slice(0,8),svg=container(id,'Comparación de aplicaciones',visible.length*51+40),max=Math.max(1,...visible.map(r=>r.count));
    visible.forEach((row,i)=>{const y=i*51+17,group=node('g',{'class':'chart-choice'});group.append(node('text',{x:0,y,'class':'chart-label'},row.label.length>55?row.label.slice(0,52)+'…':row.label),node('text',{x:710,y,'text-anchor':'end','class':'chart-value'},format.format(row.count)));let offset=0;
      segments.forEach(segment=>{const count=row.records.filter(segment.test).length,width=count/max*720;if(width)group.append(node('rect',{x:offset,y:y+10,width,height:12,fill:segment.color}));offset+=width;});interactive(group,`${row.label}: ${row.count}`,onSelect?()=>onSelect(row):null);svg.append(group);
    });
    segments.forEach((segment,i)=>svg.append(node('circle',{cx:7+i*185,cy:visible.length*51+23,r:4,fill:segment.color}),node('text',{x:18+i*185,y:visible.length*51+27,'class':'axis-label'},segment.label)));
  }
  root.ResearchCharts={bars,donut,trend,heatmap,stacked,palette};
})(globalThis);
