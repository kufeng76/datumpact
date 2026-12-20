"use strict";
let monitoring=null;
const outcomes={
  OK:["成功","green","本次查询通过了全部检查。"],
  NOT_READY:["批次未就绪","amber","核对清单是否到达、批次是否就绪。未就绪不能当作零。"],
  CHECK_FAILED:["检查失败","red","按规则标识核对该版本的质量 SQL 和独立清单，再重新查询。"],
  OUTPUT_INVALID:["输出异常","red","核对输出行数、字段、类型与最小值约束。"],
  TIMEOUT:["查询超时","red","检查数据源负载、查询计划和执行时限。"],
  SOURCE_UNAVAILABLE:["来源不可用","red","检查连接器配置、连接池和数据源可用性。"],
  FORBIDDEN:["授权拒绝","gray","核对当前身份的授权范围。"],
  INVALID_ARGUMENT:["参数无效","gray","核对请求契约、业务日期和范围格式。"],
  UNKNOWN:["暂无观测","gray","当前版本和范围尚无观测。"]
};
const opsTime=t=>new Date(t).toLocaleString("zh-CN",{month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"});
const opsTag=s=>tag(outcomes[s]?.[0]||s,outcomes[s]?.[1]||"gray");
const optionFor=(value,label,current,verbatim=false)=>`<option ${verbatim?'translate="no"':""} value="${esc(value)}" ${value===current?"selected":""}>${esc(label)}</option>`;
const opsTarget=r=>`<div class="ops-target"><b>${esc(r.product)}</b><small>v${esc(r.version)}</small></div>`;

async function loadMonitor(scope,filter={},page=1,until=null,focus=false) {
  const view=await api("monitor",{...scope,...filter,page,until});
  if(!monitoring){
    resetEditor();
    wizard=null;
  }
  document.body.classList.remove("open");
  monitoring={scope,filter,view};
  sidebar();
  drawMonitor();
  if(focus)$("#records").scrollIntoView({block:"start"});
  else window.scrollTo(0,0);
}
async function changeMonitor(){
  const product=$("#ops-product").value;
  const version=product===monitoring.scope.product?$("#ops-version").value:"";
  try{ await loadMonitor({hours:Number($("#ops-hours").value),product,version}); }
  catch(error){drawMonitor();throw error;}
}
function drawMonitor(){
  const {scope,view:v}=monitoring;
  const versions=catalog.versions.filter(p=>p.name===scope.product);
  const ms=x=>x===null?"—":x+" ms";
  const current=catalog.products.find(p=>p.name===scope.product&&p.deployed);
  $("#crumb").innerHTML="Studio <span>/</span> <b>运行监控</b>";
  main.innerHTML=`<div id="ops">
    <div class="flex wrap"><h1>运行监控</h1><span class="spacer"></span>
      <small>更新于 ${opsTime(v.until)}</small>${btn("ops-refresh","刷新","","refresh")}</div>
    <div class="ops-tools">
      <select aria-label="监控产品" id="ops-product"><option value="">全部产品</option>
        ${catalog.products.map(p=>optionFor(p.name,title(p)+" · "+p.name,scope.product,!p.builtin)).join("")}</select>
      <select aria-label="监控版本" id="ops-version" ${scope.product?"":"disabled"}><option value="">全部版本</option>
        ${versions.map(p=>optionFor(p.version,"v"+p.version+(p.deployed?" · 当前":""),scope.version)).join("")}</select>
      <select aria-label="时间范围" id="ops-hours">${[[1,"最近 1 小时"],[24,"最近 24 小时"],[168,"最近 7 天"]].map(([h,l])=>optionFor(h,l,scope.hours)).join("")}</select>
      <button data-action="ops-health" ${current&&(!scope.version||current.version===scope.version)?"":'disabled title="请先选择已发布产品和当前版本"'}>${icon("pulse")}查看健康</button>
    </div>
    <div class="ops-metrics">
      <section class="panel">正式调用<strong id="calls">${v.total}</strong><small>成功 ${v.counts.OK||0} 次</small></section>
      <section class="panel">成功率<strong>${v.success_pct===null?"—":v.success_pct+"%"}</strong><small>含授权与参数拒绝</small></section>
      <section class="panel">P95 耗时<strong>${ms(v.p95_ms)}</strong><small>平均 ${ms(v.average_ms)}</small></section>
      <section class="panel">质量异常<strong class="${v.pending?"fail":""}">${v.quality}</strong><small>待确认 ${v.pending} 条</small></section>
    </div>
    <div class="ops-charts">${trendChart(v,scope.hours)}
      <section class="panel"><h2>状态分布</h2>
        ${Object.entries(v.counts).sort((a,b)=>b[1]-a[1]).map(([status,n])=>`<button class="ops-status" data-action="ops-status-${esc(status)}">
        ${opsTag(status)}<progress value="${n}" max="${v.total}"></progress><b>${n}</b>${icon("arrow")}</button>`).join("")||"<p>暂无正式调用</p>"}</section></div>
    <section class="panel" id="issues"><div class="flex wrap"><h2>质量异常 ${tag(v.pending+" 待确认",v.pending?"amber":"gray")}</h2>
      <small>按待确认数列出前 5 组</small><span class="spacer"></span>${btn("ops-pending","仅看待确认","link")}</div>
      ${v.issues.map((r,i)=>`<div class="ops-row">${opsTarget(r)}
        <div>${opsTag(r.status)} ${code(r.rule||r.stage)}</div>
        <small>最近 ${opsTime(r.latest)}</small>
        <span>${r.pending} 待确认 / ${r.total} 次</span>${btn("ops-group-"+i,"查看记录","bare link","arrow")}</div>`).join("")||"<p>所选时间和版本内没有质量异常。</p>"}</section>
    ${recordList()}
    <p>统计进入执行器并留下追踪的正式查询。排除试跑、模拟场景和健康读取。时间按本机时区显示。</p>
  </div>`;
}
function trendChart(v,hours){
  const peak=Math.max(1,...v.trend.map(b=>b.total)), width=600/v.trend.length;
  const label=hours===1?"5 分钟":hours===24?"2 小时":"24 小时";
  const height=n=>n*102/peak;
  const tick=t=>opsTime(t).slice(0,-3);
  return `<section class="panel"><div class="flex wrap"><h2>调用趋势</h2><small>每 ${label}</small><span class="spacer"></span>
    <small class="legend">其他调用</small><small class="legend issue">质量异常</small></div>
    <svg viewBox="0 0 600 136" role="img" aria-label="按时间排列的调用次数和质量异常次数">
      <path d="M0 28H600 M0 79H600 M0 130H600" stroke="#e6ebf3" stroke-dasharray="4 3"/>
      ${v.trend.map((b,i)=>{
        const x=(i+.5)*width, y=130-height(b.total);
        const start=new Date(Date.parse(v.since)+i*hours*3600000/v.trend.length);
        return `<g><title>${tick(start)} 起，共 ${b.total} 次，质量异常 ${b.quality} 次</title>
          <rect x="${x-12}" y="24" width="24" height="106" rx="4" fill="#f3f6fc"/>
          <rect x="${x-12}" y="${y}" width="24" height="${height(b.total)}" fill="#5279ed"/>
          <rect x="${x-12}" y="${y}" width="24" height="${height(b.quality)}" fill="#ee9560"/>
          <text x="${x}" y="${y-7}" text-anchor="middle" font-size="14" fill="#455674">${b.total||""}</text></g>`;
      }).join("")}</svg>
    <div class="flex"><small>${tick(v.since)}</small><span class="spacer"></span><small>${tick(v.until)}</small></div></section>`;
}
function recordList(){
  const {filter:f,view:v}=monitoring;
  return `<section class="panel" id="records">
    <div class="flex wrap"><h2>查询记录</h2><small>共 ${v.matched} 条</small>
    ${f.pending?tag("待确认","amber"):""}${f.status?opsTag(f.status):""}${code(f.rule||f.stage)}
    <span class="spacer"></span>${btn("ops-clear","清除筛选","bare link")}</div>
    <div class="flex wrap ops-find"><input id="ops-id" aria-label="追踪 ID" placeholder="输入完整追踪 ID" value="${esc(f.trace_id)}">
      ${btn("ops-find","查找","","search")}</div>
    ${v.records.map((r,i)=>`<div class="ops-row log">
        ${opsTarget(r)}<div>${opsTag(r.status)} ${code(r.rule||r.stage)}</div>
        <small>${opsTime(r.observed_at)} · ${r.duration_ms} ms</small>
        <span>${r.acknowledged_at?"已确认":r.quality?"待确认":""}</span>
        ${btn("ops-detail-"+i,"详情","bare link","arrow")}</div>`).join("")||"<p>没有符合条件的记录，可清除筛选或调整产品与时间范围。</p>"}
    <div class="flex ops-pages"><small>第 ${v.page} 页</small><span class="spacer"></span>
      <button data-action="ops-prev" ${v.page<=1?"disabled":""}>上一页</button>
      <button data-action="ops-next" ${v.page*v.page_size>=v.matched?"disabled":""}>下一页</button></div></section>`;
}
function traceDialog(r){
  const ack=r.quality&&!r.acknowledged_at;
  modal("追踪详情",`<p>${opsTag(r.status)}　${code(r.status)}</p>
    ${opsTarget(r)}<p>${opsTime(r.observed_at)} · ${r.duration_ms} ms</p>
    <p>执行阶段　${code(r.stage)}<br>触发规则　${code(r.rule||"—")}</p>
    <p>追踪 ID　<button class="bare link" data-trace="${esc(r.trace_id)}">${icon("copy")}复制</button><br>${code(r.trace_id)}</p>
    <p>${esc(outcomes[r.status]?.[2])}</p>
    ${r.acknowledged_at?tag("已确认 · "+(r.acknowledged_by||"历史记录")+" · "+opsTime(r.acknowledged_at),"blue"):ack?"<p>确认只标记本条记录，保留原结果和健康状态。</p>":""}`,
    ack?"ops-ack-"+r.trace_id:null,"确认已查看");
}
function healthDialog(p){
  dialog.innerHTML=`<h2>产品健康</h2><p>${esc(p.name)} · v${esc(p.version)}<br>读取当前版本和授权范围的最近观测，不发起查询。</p>
    <label>业务日期<input id="health-day" type="date" value="${esc(p.defaults[p.day])}"></label>
    <label>授权范围<select id="health-scope">${p.grants.map(g=>optionFor(g,g,p.defaults[p.scope])).join("")}</select></label>
    <p id="observation" role="status"></p>
    <div class="actions">${btn("close","关闭")}${btn("ops-read","读取观测","primary")}</div>`;
  dialog.querySelectorAll("select,input").forEach(el=>el.oninput=()=>$("#observation").textContent="");
  dialog.showModal();
}
async function monitorAction(a){
  if(a==="monitor"||a==="ops-refresh"){
    catalog=await api("catalog");
    if(a==="monitor")return loadMonitor({hours:24,product:"",version:""});
    return loadMonitor(monitoring.scope,monitoring.filter);
  }
  const {scope,filter,view:v}=monitoring;
  const records=(f,s=scope)=>loadMonitor(s,f,1,null,true);
  const p=catalog.products.find(r=>r.name===scope.product);
  if(a==="ops-health")return healthDialog(p);
  if(a==="ops-read"){
    const params=()=>({[p.day]:$("#health-day").value,[p.scope]:$("#health-scope").value});
    const parameters=params();
    const r=await api("monitor-health",{name:p.name,parameters});
    if(!dialog.open||JSON.stringify(parameters)!==JSON.stringify(params()))return;
    $("#observation").innerHTML=r.status!=="OK"?opsTag(r.status):r.version!==p.version?"版本已变化，请刷新。":
      `${opsTag(r.observation)} ${code(r.observation)}<br>${r.observed_at?new Date(r.observed_at).toLocaleString("zh-CN"):"该日期与范围尚无观测"}`;
    return;
  }
  if(a==="ops-prev"||a==="ops-next")return loadMonitor(scope,filter,v.page+(a==="ops-prev"?-1:1),v.until,true);
  if(a==="ops-clear")return records({});
  if(a==="ops-find")return records({trace_id:$("#ops-id").value.trim().toLowerCase()});
  if(a==="ops-pending")return records({pending:true});
  if(a.startsWith("ops-status-"))return records({status:a.slice("ops-status-".length)});
  if(a.startsWith("ops-group-")){
    const {product,version,status,stage,rule}=v.issues[Number(a.slice("ops-group-".length))];
    return records({status,stage,rule:rule||""},{product,version,hours:scope.hours});
  }
  if(a.startsWith("ops-detail-"))return traceDialog(v.records[Number(a.slice("ops-detail-".length))]);
  if(a.startsWith("ops-ack-")){
    await api("monitor-ack",{trace_id:a.slice("ops-ack-".length)});
    dialog.close();
    return loadMonitor(scope,filter,filter.pending?1:v.page,v.until,true);
  }
}
