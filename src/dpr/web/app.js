"use strict";
const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
// User text and reviewed business definitions must survive language changes verbatim.
const original = value => `<span translate="no">${esc(value)}</span>`;
const displayTitle = p => p.builtin ? esc(title(p)) : original(title(p));
const paths = {
  pulse:"M2 12h5l3-9 4 18 3-9h5",
  box:"m3 7 9-5 9 5v10l-9 5-9-5Z M3 7l9 5 9-5m-9 5v10M7 5l9 5",
  folder:"M3 6q0-2 2-2h5l3 3h6q2 0 2 2v9q0 2-2 2H5q-2 0-2-2Z M3 10h18",
  road:"M7 3 3 21m14-18 4 18M12 3v4m0 4v3m0 4v3",
  search:"M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
  add:"M12 5v14M5 12h14", help:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3q-1 .5-1 2m0 2v.4",
  menu:"M3 6h18M3 12h18M3 18h18", run:"m6 4 13 8-13 8Z", settings:"M3 7h4m4 0h10M3 17h10m4 0h4M7 4v6h4V4ZM13 14v6h4v-6Z",
  ok:"m5 12 4 4 10-10", no:"M6 6l12 12M18 6 6 18",
  clock:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2",
  copy:"M9 9h11v12H9ZM5 16H3V3h12v2",
  shield:"M12 2 3 6v5q0 7 9 11 9-4 9-11V6ZM8 12l3 3 5-6",
  code:"m7 7-5 5 5 5m10-10 5 5-5 5M14 3l-4 18", arrow:"M4 12h16m-6-6 6 6-6 6",
  down:"M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4", table:"M3 4h18v16H3ZM3 10h18M10 10v10",
  refresh:"M4 11a8 8 0 1 1 2 7M4 5v6h6", db:"M3 6a9 4 0 1 0 18 0 9 4 0 1 0-18 0M3 6v12a9 4 0 0 0 18 0V6M3 12a9 4 0 0 0 18 0",
};
function icon(name) {
  return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
}
const btn = (action, caption, style="", symbol="") => `<button data-action="${action}" class="${style}">${symbol?icon(symbol):""}${caption}</button>`;
const tag = (text, color="green") => `<span class="tag ${color}">${esc(text)}</span>`;
const code = text => `<code>${esc(text)}</code>`;
const title = p => p.builtin ? (p.scope==="dept"?"部门延期项目":"收费站日通行量") : p.description.purpose;
const unit = p => p.builtin ? (p.scope==="dept"?"项":"车次") : "条";
const symbol = p => p.builtin ? (p.scope==="dept"?"folder":"road") : "box";
const main = $("main");
const dialog = $("dialog");
const tabs = ["查询工作台","契约与血缘","版本管理","接入示例"];
const scenes = {normal:"正常批次",late:"模拟迟到",missing:"清单缺失",mismatch:"对账不符"};
let key=location.hash.slice(1) || sessionStorage.getItem("dpr-key");
history.replaceState(null,"","/");
let catalog, product, tab=0, params, scenario, result, records=[], wizard, step, mapping, preview, busy=false;
let toastTimer, startChoice;
const specs=new Map();
function toast(text) {
  clearTimeout(toastTimer);
  $("#toast").textContent=text;
  $("#toast").hidden=false;
  toastTimer=setTimeout(()=>$("#toast").hidden=true,4300);
}
async function api(action, body={}) {
  const res=await fetch("/console/"+action,{method:"POST",headers:{"content-type":"application/json","X-DPR-Console":key},body:JSON.stringify(body)});
  if(res.status===403) {
    if(catalog)signOut();
    sessionStorage.removeItem("dpr-key");
    $("#shell").hidden=true;
    $("#login").hidden=false;
  }
  if(res.ok && (action==="export"||action==="draft-zip")) return res.blob();
  const value=await res.json();
  if(!res.ok) throw Error(value.error || "操作失败");
  return value;
}
function sidebar() {
  for(const page of ["members","queue"])$("#"+page).classList.toggle("selected",teamPage===page);
  $("#monitor").classList.toggle("selected",!!monitoring);
  $("#studio").classList.toggle("selected",library);
  const query=$("#filter").value.trim().toLowerCase();
  const items=catalog.products.filter(p=>(title(p)+" "+(p.builtin?english[title(p)]:"")+" "+p.name+" "+p.description.purpose).toLowerCase().includes(query));
  $("#count").textContent=items.length;
  $("#products").innerHTML=items.map(p=>`<button class="product ${!teamPage&&!monitoring&&!library&&!wizard&&p.name===product?.name?"selected":""}" data-product="${esc(p.name)}">
    ${icon(symbol(p))}<span>${displayTitle(p)}</span><i class="${p.deployed?"":"inactive"}"></i></button>`).join("")||'<p>没有匹配的产品</p>';
}
async function refresh(name, retry=null) {
  catalog=await api("catalog");
  sessionStorage.setItem("dpr-key",key);
  $("#login").hidden=true;
  $("#shell").hidden=false;
  $("#secret").value="";
  configureSession();
  if(isRole("developer"))return studio();
  if(isRole("reviewer"))return showQueue();
  if(isRole("operator")&&!name)return monitorAction("monitor");
  if(!catalog.products.length){
    main.innerHTML="<section class='panel'><h2>暂无可用产品</h2><p>请联系管理员核对部署与授权。</p></section>";
    return;
  }
  const initial=catalog.products.find(p=>p.deployed&&p.builtin)
    ||catalog.products.find(p=>p.deployed)||catalog.products[0];
  const current=catalog.products.find(p=>p.name===name);
  await select((current||initial).name,current?retry:null);
}
async function select(name, retry=null) {
  resetEditor();
  wizard=null;
  product=catalog.products.find(p=>p.name===name);
  scenario="normal";
  params={...product.defaults};
  if(retry&&retry[product.day]&&product.grants.includes(retry[product.scope]))
    params={[product.day]:retry[product.day],[product.scope]:retry[product.scope]};
  result=null;
  tab=product.deployed&&!isRole("operator")?0:2;
  sidebar();
  document.body.classList.remove("open");
  render();
  if(product.deployed&&!isRole("operator")) await query();
}
async function query() {
  result=null;
  render();
  const parameters={...params};
  const answer=await api("query",{name:product.name,parameters,scenario});
  if(Object.keys(parameters).some(k=>params[k]!==parameters[k]))return;
  if(answer.version && product.version!==answer.version){
    result={stale:true};
    render();
    return toast("版本已变化，请刷新并重查。");
  }
  // Reject a malformed success before showing it or adding it to session history.
  const {data,status,trace_id,duration_ms}=answer;
  if(status==="OK" && (answer.product!==product.name || answer.version!==product.version ||
      !data || Object.keys(data).length!==1 || !Number.isSafeInteger(data[product.column]) ||
      data[product.column]<(product.minimum??0))) {
    result={status:"OUTPUT_INVALID",duration_ms};
    return render();
  }
  result=answer;
  if(trace_id) records.unshift({status,trace_id,duration_ms,name:product.name,time:new Date().toLocaleTimeString("zh-CN"),scenario});
  records=records.slice(0,30);
  render();
}
function render() {
  if(wizard) return drawWizard();
  const p=product;
  $("#crumb").innerHTML=`数据产品 <span>/</span> <b>${displayTitle(p)}</b>`;
  main.innerHTML=`<div class="producthead"><div class="mark ${symbol(p)}">${icon(symbol(p))}</div>
  <div class="heading"><div class="flex"><h1>${displayTitle(p)}</h1>${p.deployed?tag("已发布"):tag("已停用","gray")}<code id="product-version">v${esc(p.version)}</code></div>
  <div class="mono">${esc(p.name)}<button data-action="copyid" class="bare" aria-label="复制产品标识">${icon("copy")}</button></div></div></div>
  ${isRole("admin")?`<div class="tabs">${tabs.map((t,i)=>btn("tab"+i,t,tab===i?"active":"")).join("")}</div>`:"<br>"}
  ${tab===0&&result?.stale?`<section class="panel"><h2>产品版本已变化</h2>
    <p>为避免引用旧口径，已隐藏查询结果。刷新后将使用新版本重查，请核对日期、授权范围和指标定义。</p>
    ${btn("retry-version","刷新并重查","primary","refresh")}</section>`:[workbench,contracts,versions,integration][tab]()}`;
  if(busy) {
    for(const button of main.querySelectorAll("button:not(.tabs button):enabled")) {
      button.disabled=true;
      button.dataset.pending="";
    }
  }
}
function workbench() {
  const p=product;
  if(!p.deployed) return `<section class="panel"><h2>产品已停用</h2>${btn("tab2","前往版本管理")}</section>`;
  const scope=p.grants.includes(params[p.scope])?params[p.scope]:p.grants[0];
  return `<div class="grid"><section class="panel inputs">
    <h2>${icon("settings")}查询参数</h2>
    <label>业务日期 <small>${esc(p.day)}</small><input type="date" id="day" max="2026-12-16" value="${esc(params[p.day])}"></label>
    <label>${!p.builtin?"授权范围":p.scope==="dept"?"部门编码":"站点编码"} <small>${esc(p.scope)}</small>
    <select id="scope" aria-label="查询范围">${p.grants.map(g=>`<option ${scope===g?"selected":""}>${esc(g)}</option>`).join("")}</select></label>
    ${p.builtin&&isRole("admin")?`<div class="line"></div><div class="flex"> <b>模拟场景</b> <span class="spacer"></span>${scenario!=="normal"?btn("restore","恢复正常","bare link","refresh"):tag("仅限沙箱","gray")}</div>
    <div class="scenarios">${Object.entries(scenes).map(([k,v])=>btn("scene-"+k,v,scenario===k?"chosen":"")).join("")}</div>`:isRole("consumer")?"<p>当前授权仅限此产品和范围。</p>":"<p>自建产品使用导入的样本与清单，不提供故障模拟。</p>"}
    ${btn("run","运行查询","primary wide","run")}
    </section><div class="stack">${decision(result,unit(p),p.column)}${evidence(result)}</div></div>
    ${recent()}`;
}
function decision(r,unit,column) {
  if(!r) return `<section class="panel empty">${icon("run")} <b>运行查询查看结果</b></section>`;
  const ok=r.status==="OK";
  const message=({NOT_READY:"批次未就绪",CHECK_FAILED:"质量检查失败",INVALID_ARGUMENT:"请检查请求参数",FORBIDDEN:"范围未授权",TIMEOUT:"查询超时",SOURCE_UNAVAILABLE:"数据源不可用",OUTPUT_INVALID:"输出不符合契约"})[r.status]||"暂时无法查询";
  return `<section id="decision" class="panel decision ${ok?"":r.status==="NOT_READY"?"wait":"error"}">
    ${ok?'<img alt="" src="/layers.svg">':""}
    <div class="flex"><b>查询结果</b>${tag(r.status,ok?"green":r.status==="NOT_READY"?"amber":"red")}</div>
    ${ok?`<div class="number"><strong id="metric">${esc(r.data[column])}</strong> ${unit}</div><div class="mono">${esc(column)}</div>`:
      `<h2>${message}</h2><p>${r.status==="NOT_READY"?"请核对上游清单与发布状态，未就绪时不能判定为零。":r.rule?"请检查规则 "+esc(r.rule)+"，本次不返回指标。":"本次不返回指标，请核对授权和输入后重新运行。"}</p>`}
    <div class="timing">${icon("clock")}${esc(r.duration_ms)} ms</div></section>`;
}
const rules={suite:"隔离测试",metric:"业务预期值",manifest:"批次清单就绪",validProject:"项目字段完整性",uniqueProject:"项目唯一性",uniqueRows:"记录唯一性",distinctEvents:"通行事件唯一性",reconcile:"清单数量对账",reconcileEvents:"清单数量对账",singleRow:"输出契约",oneMetric:"输出契约"};
function evidence(r) {
  const checks=r?.checks||[];
  return `<section class="panel evidence"><div class="flex"><h2>${icon("shield")}检查证据</h2>
    <span class="spacer"></span><small>${checks.length?`已执行 ${checks.length} 项`:"暂无检查"}</small></div>
    ${checks.map(c=>`<div class="check"><span class="dot ${c.status==="OK"?"pass":"fail"}">${icon(c.status==="OK"?"ok":"no")}</span>
    ${esc(rules[c.id]||"质量规则")}${code(c.id)}<span class="spacer"></span><span class="${c.status==="OK"?"pass":"fail"}">${c.status==="OK"?"通过":c.status==="NOT_READY"?"未就绪":"未通过"}</span></div>`).join("")||"<p>每次查询都会重新检查清单和契约。</p>"}</section>`;
}
function recent() {
  const rows=records.filter(r=>r.name===product.name).slice(0,5);
  return `<section class="panel history"><div class="flex"><h2>${icon("clock")}最近查询</h2><span class="spacer"></span><small>当前会话</small></div>
    <div class="scroll"><table><thead><tr><th>时间</th><th>场景</th><th>状态</th><th>耗时</th><th>追踪 ID</th></tr></thead><tbody>
    ${rows.map(r=>`<tr><td>${esc(r.time)}</td><td>${scenes[r.scenario]}</td><td>${tag(r.status,r.status==="OK"?"green":"amber")}</td><td>${esc(r.duration_ms)} ms</td><td><button class="bare link" data-trace="${esc(r.trace_id)}">${code(r.trace_id.slice(0,14)+"…")}${icon("copy")}</button></td></tr>`).join("")}</tbody></table></div></section>`;
}
function block(heading,text) {
  return `<section class="panel block"><div class="flex"><h2>${icon("code")}${esc(heading)}</h2><span class="spacer"></span>${btn("copy","复制","bare link","copy")}</div><pre>${esc(text)}</pre></section>`;
}
function contracts() {
  const p=product;
  return `<section class="panel"><h2>${icon("db")}数据血缘</h2>
    <div class="lineage"><div>输入契约 ${code(p.lineage.input_version)}<b>${p.tables.map(esc).join(" · ")}</b>${code(p.lineage.input)}</div>${icon("arrow")}<div>查询绑定<b>${esc(p.name)}</b>${code(p.role)}</div>${icon("arrow")}<div>输出契约 ${code(p.lineage.output_version)}<b>${esc(p.column)} · 整数 ≥ ${p.minimum}</b>${code(p.lineage.output)}</div></div>
    <h3>业务口径</h3><p>${p.builtin?esc(p.description.purpose):original(p.description.purpose)} ${esc(p.description.limitations)}</p>
    <h3>发布条件</h3><p>清单状态为 ${code(p.ready)}，依次通过 ${p.rules.map(code).join(" → ")}。</p></section>
    ${block("指标 SQL",p.sql)}${block("请求契约",JSON.stringify(p.schema,null,2))}`;
}
function versions() {
  const p=product, rows=catalog.versions.filter(v=>v.name===p.name);
  const changes=catalog.history.filter(v=>v.name===p.name);
  return `<section class="panel"><div class="flex wrap"><h2>${icon("box")}版本管理</h2><span class="spacer"></span>
    ${p.builtin||!isRole("admin")?"":btn("revise","创建新版本","primary","add")}
    ${p.deployed?btn("disable","停用产品","danger"):""}
    ${!p.deployed||new Set(changes.filter(x=>x.version).map(x=>x.version)).size>1?btn("rollback","回滚版本"):""}</div>
    ${isRole("admin")?compareSelector(rows):""}
    <div class="scroll"><table><thead><tr><th>版本</th><th>状态</th><th>SHA-256</th></tr></thead><tbody>
    ${rows.map(v=>`<tr><td>v${esc(v.version)}</td><td>${v.deployed?tag("已发布"):tag("未启用","gray")}</td><td>${code(v.sha256)}</td></tr>`).join("")}</tbody></table></div></section>
    ${reviewHistory(p.name)}
    <section class="panel"><h2>${icon("clock")}部署记录</h2>${changes.map(v=>`<p>${code(v.happened+" UTC")}　${({disable:"停用",rollback:"回滚",activate:"发布"})[v.action]}　${esc(v.version)}　${esc(v.actor||"")}</p>`).join("")}</section>`;
}
function shellArg(value) {
  return "'" + String(value).replaceAll("'", "'\\''") + "'";
}
function integration() {
  const p=product;
  const body=JSON.stringify(params);
  const home=catalog.workspace || "var/console";
  const python=catalog.installed_python ? shellArg(catalog.installed_python)+" -I" : "";
  const verify=python ? python+" -m dpr.cli.verify" : ".venv/bin/python tools/tour/query.py";
  const checkCommand=`${verify} --product ${shellArg(p.name)} --params ${shellArg(body)} --version ${shellArg(p.version)} --field ${shellArg(p.column)} -- ${shellArg(home)} ${location.port}`;
  const verifyBlock=p.deployed?`<section class="panel block"><div class="flex wrap">
    <h2>${icon("shield")}验证当前产品 · REST + MCP</h2><span class="spacer"></span>${btn("copy","复制验证命令","bare link","copy")}</div>
    <p>使用查询工作台的参数，只读核对当前产品、版本、输出字段和两个入口的结果。升级后请重新复制。可在 -- 前加 --expect 数字。</p>
    <pre>${esc(checkCommand)}</pre></section>`:"";
  const pathArg=path=>!python && home==="var/console" ? path : shellArg(path);
  const auth=`export DPR_TOKEN="$(cat ${pathArg(home+"/consumer.key")})"`;
  const mcp=`${python || "PYTHONPATH=src .venv/bin/python"} -m dpr --home ${pathArg(home)} mcp`;
  const curl=`${auth}
printf 'Authorization: Bearer %s\\n' "$DPR_TOKEN" | curl --noproxy '*' -sS -H @- \\
  -H 'Content-Type: application/json' -d ${shellArg(body)} \\
  ${location.origin}/v1/products/${p.name}/query`;
  return `<p>${python?"保持控制台运行，在启动控制台的目录执行。":"在仓库根目录执行。以下命令已选中当前工作区。"}请保管好消费令牌。</p>
    ${scenario==="normal"?"":'<p class="notice warn">故障模拟仅在 Studio 生效。以下命令查询已发布的数据，不会重现模拟故障。</p>'}
    ${verifyBlock}
    ${block("REST · 查询指标",curl)}${block("MCP · 启动标准输入输出服务",auth+"\n"+mcp)}
    ${block("MCP · 调用工具",JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/call",params:{name:"query_product",arguments:{product_id:p.name,parameters:params}}},null,2))}`;
}

function field(k,label,area=false,file=false) {
  const value=esc(wizard[k]);
  const control=area?`<textarea spellcheck="false" id="${k}" aria-label="${label}">${value}</textarea>`:`<input id="${k}" value="${value}" aria-label="${label}">`;
  return `<div class="field"><div class="flex"><label for="${k}">${label}</label><span class="spacer"></span>${file?`<label class="upload">${icon("down")} 读取文件<input hidden type="file" accept=".csv,.sql,.txt" data-file="${k}"></label>`:""}</div>${control}</div>`;
}
function starts(){
  const entry=startChoice==="blank"?{blank:"从 SQL 创建"}:{custom:"从已有 SQL 开始"};
  const choices={...entry,orders:"订单统计示例",project:"项目延期数",station:"收费站通行量"};
  return Object.entries(choices).map(([id,label])=>btn(id,label,id===startChoice?"chosen":"")).join("");
}
function mappingControls(){
  const project=wizard.profile==="project";
  const codes=Array.from({length:project?8:7},(_,i)=>(project?"D0":"S00")+(i+1));
  return `<div class="mapping">
    <b>沙箱范围 · ${esc(mapping.scope[0])}</b>
    <p>允许 ${codes[0]}–${codes.at(-1)}，业务日在 2026-12-17 之前。若样本使用其他编码，可在两份 CSV 中同步替换范围列。仅改当前表单，不改文件、应到数或授权。</p>
    <div class="flex wrap">
    <label>原样本编码（可选）<input id="original" maxlength="512" placeholder="例如 BR021"></label>
    <label>沙箱编码<select id="target">${codes.map(c=>`<option ${wizard.scope===c?"selected":""}>${c}</option>`).join("")}</select></label>
    ${btn("remap","映射到沙箱","", "refresh")}</div></div>`;
}
function showProblem(error){
  const box=$("#preflight-error");
  box.textContent=error.message;
  box.hidden=false;
  box.scrollIntoView({block:"nearest"});
}
function stateHint(){
  const box=$("#state-hint");
  if(!box)return;
  const ready=$("#ready").value;
  const rows=mapping.states.filter(([,d,s])=>d===$("#day").value&&s===$("#scope").value);
  const mismatch=rows.length!==1||rows[0][3]!==ready;
  box.className=mismatch?"notice warn":"notice";
  box.innerHTML=rows.length===0?"当前日期和范围未匹配到清单。请核对表头、日期和范围，再补充独立清单。":
    rows.length>1?"同一日期和范围匹配到多条清单，请核对独立来源。":
    `清单第 ${esc(rows[0][0])} 行为「${original(rows[0][3])}」，契约要求「${original(ready)}」。`+
      (mismatch?"状态不一致。请先核实上游约定，再检查上方就绪状态或返回导入样本。":"状态一致，试跑时还会核对行数。");
}
function drawWizard(){
  $("#crumb").innerHTML='数据产品 <span>/</span> <b>制作向导</b>';
  const steps=["定义指标","导入样本","确认口径","试跑预览"];
  let content="";
  if(step===0){
    content=`<div class="flex wrap"><h2>选择起点</h2><span class="spacer"></span>${starts()}</div>
    <p>单表 SQLite COUNT(*) · 日期与范围使用两个命名参数。先用 SQL 和 DDL 预检，无需上传样本。标识与口径留空可生成建议。切换起点会重置表单。</p>
    <div class="pair">${field("name","产品标识")}${field("version","产品版本")}</div>
    ${field("purpose","指标名称与口径")}
    <div class="pair">${field("sql","查询 SQL",true,true)}${field("ddl","表结构 DDL",true,true)}</div>
    <p>DDL 仅解析列定义。可用 DATE、TEXT、INTEGER 和 NOT NULL。</p>${assistantPanel()}${editorTools()}`;
  } else if(step===1){
    content=`<div class="flex wrap"><h2>${icon("table")}确认字段映射</h2>${tag("SQL 与 DDL")}</div>
    <p id="preflight">预检通过 · 已识别单表计数、日期和范围。请确认唯一键、批次清单及授权。</p>
    <p>产品 ${code(wizard.name)} · ${original(wizard.purpose)}</p>
    ${["custom","blank"].includes(startChoice)?`<div class="pair">${field("name","产品标识")}${field("purpose","指标名称与口径")}</div>`:""}
    <div class="lineage"><div>事实表<b>${esc(mapping.table)}</b>${code(mapping.columns.join(", "))}</div>${icon("arrow")}<div>请求参数<b>${esc(mapping.day.join(" → :"))}</b>${code(mapping.scope.join(" → :"))}</div>${icon("arrow")}<div>输出指标<b>${esc(mapping.column)}</b>非负整数</div></div>
    <p>请只使用合成或脱敏 CSV，列名和顺序需与上方映射一致。更改样本会清空清单，请最后提供独立清单。</p>
    <div class="pair">${field("csv","样本数据 CSV",true,true)}${field("manifest","独立批次清单 CSV",true,true)}</div>
    <p>清单表头为 ${code([mapping.day[0],mapping.scope[0],"state","expected_rows"].join(","))}。留空时返回未就绪，不从样本推算应到数量。</p>
    <p>上游需按业务日与范围独立提供发布状态与应到行数。</p>
    ${mappingControls()}`;
  } else if(step===2){
    content=`<h2>${icon("shield")}确认口径与检查依据</h2><p>${original(wizard.purpose)} · 每条符合过滤条件的记录计一次。按业务日与授权范围对账。</p>
    <div class="pair">${field("unique","唯一键")}${field("ready","清单就绪状态")}${field("day","试跑日期")}${field("scope","试跑范围")}</div>
    <p>${wizard.profile==="project"?"部门 D01–D08":"授权范围 S001–S007"} · 上海时间 2026-12-17 之前的业务日。范围由沙箱身份限定。</p>
    <div id="state-hint" role="status"></div>
    ${expectedInput()}
    <pre>${esc(wizard.sql)}</pre>
    <label class="confirm"><input type="checkbox" aria-label="口径与依据已确认" id="confirmed">我已确认统计口径、唯一键与清单来源，了解缺少独立清单时不能发布。</label>`;
  } else {
    content=`<div class="flex wrap"><h2>${icon("box")}${esc(wizard.name)} · v${esc(wizard.version)}</h2><span class="spacer"></span>${tag("草案结构有效","blue")}${preview.proof?tag("试跑通过 · 待审核"):tag("试跑未通过 · 不可发布","amber")}</div>
    ${verification()}
    <div class="grid preview">${decision(preview.result,"条",mapping.column)}${evidence(preview.result)}</div>
    ${preview.result.status==="FORBIDDEN"?'<p>请返回导入样本，将模拟范围映射到已授权的沙箱编码。正式授权由宿主管理。</p>':""}
    ${preview.result.status==="NOT_READY"?'<p>请返回导入样本，核对独立清单中是否有对应日期、范围和就绪状态的记录。不要用样本推算应到数。</p>':""}
    ${preview.result.rule==="reconcile"?'<p>请返回导入样本，按同一日期和范围核对独立清单的 expected_rows 与业务条件过滤前的全部样本行数。请排查缺行或重复行。</p>':""}
    ${preview.result.rule==="uniqueRows"?'<p>请返回确认口径，检查唯一键选择和样本中的重复记录。</p>':""}
    ${diagnostics()}${testsPanel()}${reviewSummary()}
    <h3>DPS 文件预览</h3>${filePreview(preview.files)}
    <p>ZIP 只包含定义和查询。发布会将样本保存在本机的独立 SQLite 沙箱，并对最终候选版本重新试跑。</p>`;
  }
  main.innerHTML=`<div class="flex wrap editor-heading"><h1>${draftRef?"编辑草稿":"新建数据产品"}</h1><small id="saved">${dirty?"未保存":draftRef?"已保存 · r"+draftRef.revision:""}</small>
    <span class="spacer"></span><span id="duplicate" ${draftRef?"":"hidden"}>${btn("duplicate","另存为副本","bare link")}</span>
    ${btn("save","保存草稿","","folder")}${btn("cancel","退出向导","bare","no")}</div>
    ${returnInfo?`<div class="notice warn"><b>退回修改 · ${esc(returnInfo.reason)} ${original(returnInfo.note)}</b>　仅恢复定义。请重新载入本地样本与独立清单，并重新核验业务预期。</div>`:""}
    <div class="steps">${steps.map((s,i)=>`<div class="${i<=step?"done":""}"><b>${i<step?icon("ok"):i+1}</b>${s}</div>`).join("")}</div>
    <section class="panel wizard">${content}<div hidden role="alert" id="preflight-error"></div><div class="actions">
    ${step?btn("back","上一步"):""}<span class="spacer"></span>
    ${step===3?btn("export","导出草案","","down")+(preview.proof?(isRole("developer")?btn("team-submit","提交审核","primary"):btn("review","审核发布","primary")):""):btn("next",["解析 SQL","确认字段映射","验证并试跑"][step],"primary","arrow")}</div></section>`;
  if(step===2)stateHint();
}
function saveForm() {
  if($("#expected"))expectation=$("#expected").value.trim();
  for(const k of Object.keys(wizard)) {
    const el=document.getElementById(k);
    if(el&&!el.closest("dialog")) wizard[k]=k==="confirmed"?el.checked:el.value;
  }
}
function modal(heading,content,action,caption) {
  dialog.innerHTML=`<h2>${esc(heading)}</h2>${content}<div class="actions">${btn("close",action?"取消":"知道了")}${action?btn(action,caption,"primary"):""}</div>`;
  if(action==="publish"||action==="reject")dialog.querySelector("[data-action="+action+"]").disabled=true;
  dialog.showModal();
}
async function preset(profile, choice=profile) {
  $("#toast").hidden=true;
  enterEditor(await api("sample",{profile}),null,choice);
}
async function act(button) {
  const a=button.dataset.action;
  if((button.dataset.product || ["team-members","team-queue","team-logout","monitor","studio","cancel","blank","new","custom","orders","project","station"].includes(a))&&!canLeave())return;
  if(a?.startsWith("team-"))return teamAction(a);
  if(a==="monitor"||a?.startsWith("ops-"))return monitorAction(a);
  if(button.dataset.product) return select(button.dataset.product);
  if(button.dataset.trace) {
    await navigator.clipboard.writeText(button.dataset.trace); return toast("已复制完整追踪 ID");
  }
  if(a==="login"){key=$("#secret").value.trim();return refresh();}
  if(a==="toggle") return document.body.classList.toggle("open");
  if(a==="help")return modal("使用指南",`<p>从左侧选择产品，输入日期与授权范围后运行查询。只有 OK 才能引用数字，未就绪不能视为零。</p><p>内置示例支持迟到、缺失和对账异常。切换场景后运行查询，点击「恢复正常」回到当前范围的原始数据。</p><p>选择「运行监控」查看正式调用与质量异常，按授权范围读取已有健康观测。</p><p>选择「新建数据产品」可从已有 SQL 预检，或使用订单、项目和收费站示例。选择「Studio 工作台」可从 SQL 制作产品、管理草稿。可选本机模型仅接收需求与表结构。控制台的密钥与消费令牌分开管理。</p>`);
  if(a==="close"){candidate=null;return dialog.close();}
  if(a==="copyid"||a==="copy"){
    await navigator.clipboard.writeText(a==="copyid"?product.name:button.closest("section").querySelector("pre").textContent);
    return toast("已复制");
  }
  if(a.startsWith("scene-")){scenario=a.slice(6);result=null;return render();}
  if(a==="restore"){scenario="normal";return query();}
  if(a==="run") return query();
  if(a==="retry-version")return refresh(product.name,{...params});
  if(["new","custom","orders","project","station"].includes(a))return preset(a==="new"?"custom":a);
  if(a==="remap"){
    saveForm();
    try{
      const mapped=await api("remap",{sql:wizard.sql,ddl:wizard.ddl,profile:wizard.profile,
        rows:wizard.csv,manifest:wizard.manifest,original:$("#original").value,target:$("#target").value});
      Object.assign(wizard,mapped);
      markChanged();
      render();
      toast("已同步替换范围编码，请核对 CSV 与试跑范围");
    }catch(e){showProblem(e);}
    return;
  }
  if(a==="cancel")return studio();
  if(["cases","report","fix","locate","rewrite"].includes(a))return testAction(a);
  if(a==="next"){
    saveForm();
    if(step===0){
      try{mapping=await api("inspect",{sql:wizard.sql,ddl:wizard.ddl});}
      catch(e){return showProblem(e);}
      if(!wizard.name||!wizard.purpose||!wizard.unique){
        try{await proposeDraft();}catch(e){return showProblem(e);}
      }
    }
    if(step===1 && (!wizard.name.trim() || !wizard.purpose.trim()))
      return showProblem(Error("请确认产品标识与统计口径。"));
    if(step===1){
      const {sql,ddl,manifest}=wizard;
      mapping.states=(await api("states",{sql,ddl,manifest})).rows;
    }
    if(step===2)preview=await api("preview",{spec:wizard,expected:expectedValue()});
    step++;
    render();window.scrollTo(0,0);return;
  }
  if(a==="back"){saveForm();step--;return render();}
  if(a==="export"||a==="draft-zip"){
    const blob=await api(a,a==="export"?{spec:wizard}:proposalInput());
    const link=document.createElement("a");
    link.href=URL.createObjectURL(blob);link.download=wizard.name+"-"+wizard.version+".zip";link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);return;
  }
  if(["review","compare","edit-review","view-diff","return","reject"].includes(a))return reviewAction(a);
  if(a==="publish"){
    if(!$("#reviewed").checked)return toast("请先审核当前版本");
    const info=await api("publish",{spec:wizard,proof:preview.proof,reviewed:true,expected:expectedValue(),accept_breaking:$("#breaking")?.checked===true});
    specs.set(info.name+"@"+info.version,{...wizard});
    dialog.close();$("#filter").value="";await refresh(info.name);toast("产品已在本地发布");return;
  }
  if(a==="revise"){
    startChoice="custom";
    const prior=specs.get(product.name+"@"+product.version);
    resetEditor();
    if(prior) wizard={...prior};
    else {
      wizard=await api("sample",{profile:product.role==="project_reader"?"project":"station"});
      Object.assign(wizard,{name:product.name,sql:product.sql,purpose:product.description.purpose,ddl:"",csv:"",manifest:"",scope:product.defaults[product.scope],day:product.defaults[product.day]});
      toast("请重新提供表结构与脱敏样本");
    }
    const parts=product.version.split(".");parts[2]=Number(parts[2])+1;
    wizard.version=parts.join(".");wizard.confirmed=false;step=0;sidebar();return render();
  }
  if(a==="disable"||a==="rollback"){
    return modal(a==="disable"?"停用产品":"回滚版本",`<p>${displayTitle(product)} · v${esc(product.version)}</p><p>${a==="disable"?"停用后，消费端将无法检索和查询该产品。":"恢复上一个已审核的部署版本。服务将重新检查绑定与兼容性。"}</p>`,"confirm-"+a,a==="disable"?"确认停用":"确认回滚");
  }
  if(a.startsWith("confirm-")){
    await api(a.slice(8),{name:product.name,version:product.deployed?product.version:null});
    dialog.close();return refresh(product.name);
  }
  return studioAction(a);
}
async function perform(task) {
  if(busy)return;
  busy=true;document.body.setAttribute("aria-busy","true");
  const controls=main.querySelectorAll(".wizard input,.wizard textarea,.wizard select,.ops-tools select:enabled");
  for(const el of controls)el.disabled=true;
  try {await task();}
  catch(e){if(dialog.open)dialog.close();toast(e.message);}
  finally{
    for(const el of controls)el.disabled=false;
    for(const button of main.querySelectorAll("button[data-pending]")) {
      button.disabled=false;
      delete button.dataset.pending;
    }
    busy=false;document.body.removeAttribute("aria-busy");
  }
}
document.addEventListener("click", e=>{
  const b=e.target.closest("button");
  if(!b||b.classList.contains("language"))return;
  // Navigation is local. A pending query can redraw the selected tab without
  // changing it. Mutations still go through the single-operation guard.
  if(b.closest(".tabs")) {
    tab=Number(b.dataset.action.slice(3));
    return render();
  }
  perform(()=>act(b));
});
function invalidateEvidence(id) {
  if($("#preflight-error"))$("#preflight-error").hidden=true;
  if(wizard&&id==="profile")wizard.scope=$("#profile").value==="project"?"D01":"S001";
  if(step===2&&["ready","day","scope"].includes(id))stateHint();
  if(id==="expected"&&$("#confirmed"))$("#confirmed").checked=false;
  if(!wizard||!Object.hasOwn(wizard,id)||id==="confirmed")return;
  if(id!=="csv"&&id!=="manifest")markChanged();
  if(id==="ddl"){wizard.csv="";wizard.manifest="";if($("#ddl").value!==wizard.ddl)$("#unique").value="";}
  if(id==="csv")$("#manifest").value="";
}
document.addEventListener("input",e=>invalidateEvidence(e.target.id));
document.addEventListener("change",e=>{
  const el=e.target;
  if(el.matches("#ops-product,#ops-version,#ops-hours"))return perform(changeMonitor);
  if(el.id==="provider")providerHint();
  if(el.id==="reviewed"||el.id==="breaking"){
    dialog.querySelector(".actions .primary").disabled=!$("#reviewed").checked||$("#breaking")?.checked===false;
  }
  if(el.id==="reason")dialog.querySelector(".actions .primary").disabled=!el.value;
  if(el.dataset.file&&el.files[0])perform(async()=>{
    if(el.files[0].size>512000) throw Error("文件过大，请选择更小的样本");
    document.getElementById(el.dataset.file).value=await el.files[0].text();
    invalidateEvidence(el.dataset.file);
    el.value="";
  });
  if(!library&&!wizard&&(el.id==="day"||el.id==="scope")){
    params[product[el.id]]=el.value;result=null;render();
  }
});
$("#secret").onkeydown=e=>{if(e.key==="Enter")$('[data-action="login"]').click();};
$("#filter").oninput=sidebar;
$("#monitor").insertAdjacentHTML("afterbegin",icon("pulse"));
$("#studio").insertAdjacentHTML("afterbegin",icon("table"));
$("#queue").insertAdjacentHTML("afterbegin",icon("shield"));
$("#members").insertAdjacentHTML("afterbegin",icon("settings"));
dialog.addEventListener("cancel",e=>{if($("#issued-key"))e.preventDefault();});
$("#toggle").innerHTML=icon("menu");
$(".search").insertAdjacentHTML("afterbegin",icon("search"));
$('[data-action="new"]').insertAdjacentHTML("afterbegin",icon("add"));
$(".help").insertAdjacentHTML("afterbegin",icon("help"));
if(key)perform(()=>refresh());
