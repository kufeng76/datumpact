"use strict";
let expectation="", repairing=false;
function expectedInput() {
  return `<label>业务预期值 <small>可选 · 本次试跑</small>
    <input id="expected" inputmode="numeric" aria-label="业务预期值" placeholder="填写独立核定的结果，留空只做契约测试" value="${esc(expectation)}"></label>`;
}
function expectedValue(){
  if(expectation==="")return null;
  if(!/^\d{1,4}$/.test(expectation)||Number(expectation)>5000)throw Error("业务预期值须为 0 到 5000 的整数");
  return Number(expectation);
}
function diagnostics() {
  const d=preview.diagnosis;
  if(!d)return "";
  const patch=Object.entries(d.patch);
  const jump=({sql:"修改 SQL",expected:"调整预期与参数",manifest:"检查清单",csv:"检查样本"})[d.field]||"调整试跑参数";
  return `<section id="diagnosis"><h2>${icon("settings")}${esc(d.title)}</h2><p>${esc(d.hint)}</p>
    ${patch.map(([field,value])=>`<p>${field==="day"?"日期":"范围"} ${code(JSON.stringify(wizard[field]))} → ${code(value)}</p>`).join("")}
    <div class="flex wrap">${patch.length?btn("fix","采用格式修复","primary"):""}${btn("locate",jump)}
    ${d.code==="metric"?btn("rewrite","辅助修正 SQL","","code"):""}</div></section>`;
}
function verification(){
  const checks=preview.suite.cases.filter(c=>c.id!=="metric");
  const metric=preview.suite.cases.find(c=>c.id==="metric");
  const ok=checks.every(c=>c.passed);
  const status=!metric?"未核验 · 未填预期值":metric.passed?"符合预期 "+expectation:
    metric.observed==="BLOCKED"?"未执行 · 样本被拦截":"不符合预期 "+expectation;
  return `<div id="verification">
    <div><small>契约测试 · 合成场景</small>${tag(checks.filter(c=>c.passed).length+" / "+checks.length,ok?"green":"red")}</div>
    <div><small>业务口径 · 独立预期</small>${tag(status,metric?.passed?"green":!metric||metric.observed==="BLOCKED"?"amber":"red")}</div>
    <div><small>当前样本 · ${esc(mapping.column)}</small>${preview.result.status==="OK"?
      tag(metric?.passed?"已核对":"待业务确认",metric?.passed?"green":"amber"):tag("不返回数字","red")}</div></div>`;
}
function noteInput(){
  return `<label>修改意见（可选，最多 240 字）<textarea id="note" aria-label="修改意见" maxlength="240" rows="2" placeholder="说明需要复核的字段或条件。请勿填写凭据和业务明细。"></textarea></label>`;
}
function testsPanel() {
  const {cases,passed}=preview.suite;
  return `<section id="suite" class="review-box"><div class="flex wrap">
    <h2>${icon("shield")}测试明细</h2>${tag(cases.filter(c=>c.passed).length+" / "+cases.length,passed?"green":"red")}
    <span class="spacer"></span>${btn("report","下载报告","bare link","down")}${btn("cases","展开测试")}</div>
    <p>${preview.result.status==="OK"?"":"当前样本试跑未通过，不能发布。"}9 个隔离场景使用独立合成数据。${expectation===""?"未填写业务预期值，未核验实际指标口径。":"另按填写的业务预期值核验当前样本。"}</p>
    <div id="cases" class="scroll" hidden><table><thead><tr><th>场景</th><th>期望状态与规则</th><th>实际状态与规则</th><th>阶段</th><th>结论</th></tr></thead>
    <tbody>${cases.map(c=>`<tr><td>${esc(c.title)}</td><td>${code(c.expected)} ${esc(c.expected_rule)}</td>
      <td>${code(c.observed)} ${esc(c.rule)}</td><td>${esc(c.stage||"业务核对")}</td>
      <td>${c.passed?tag("通过"):tag(c.observed==="BLOCKED"?"未执行":"不符","red")}</td></tr>`).join("")}</tbody></table></div></section>`;
}
function testAction(a) {
  if(a==="cases"){
    const list=$("#cases");
    list.hidden=!list.hidden;
    $('[data-action="cases"]').textContent=list.hidden?"展开测试":"收起测试";
    return;
  }
  if(a==="report"){
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([JSON.stringify(preview.suite,null,2)],{type:"application/json"}));
    link.download=wizard.name+"-"+wizard.version+"-tests.json";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    return;
  }
  const d=preview.diagnosis;
  if(a==="fix"){
    for(const k of ["day","scope"])if(d.patch[k])wizard[k]=d.patch[k];
    markChanged();
  }
  repairing=a==="rewrite";
  const field=repairing?"request":d.field;
  step=({csv:1,manifest:1,sql:0,request:0})[field]??2;
  wizard.confirmed=false;
  preview=null;
  render();
  if(repairing){
    $("#prompt").hidden=false;
    providerHint();
  }
  $("#"+field).focus();
  $("#"+field).scrollIntoView({block:"center"});
}

const returnReasons={semantics:"口径待核实",contract:"契约需调整",evidence:"清单依据不足",tests:"测试需补充"};
function reviewSummary() {
  const r=preview.review;
  if(!r)return "";
  if(r.blocked){
    const text=r.blocked==="version"?"此版本已登记，请修改版本号。":"不能更换既有产品的授权类型。";
    return `<div id="diagnosis"><h2>暂不可发布</h2><p>${text}</p><div class="flex wrap">${btn("edit-review","返回编辑")}${btn("view-diff","查看差异")}</div></div>`;
  }
  return `<section class="review-box"><div class="flex wrap"><h2>${icon("box")}发布前对比</h2>
    ${r.base?code("v"+r.base.version+" → "):tag("首次发布","blue")}${code("v"+r.target.version)}
    <span class="spacer"></span>${btn("view-diff","查看差异")}</div>
    <p>${r.changes.map(c=>esc(c.label)).join("、")||(r.base?"版本号更新，核对项无变化":"暂无已发布版本作为基准。")}
    ${r.breaking?" · 存在不兼容变更，请检查调用方。":""}</p></section>`;
}
function compareSelector(rows) {
  if(rows.length<2)return "";
  const target=rows.find(r=>r.deployed)||rows[rows.length-1];
  const base=rows.find(r=>r!==target);
  const picker=(id,label,selected)=>`<label>${label}<select id="${id}" aria-label="${label}">
    ${rows.map(r=>`<option value="${esc(r.version)}" ${r===selected?"selected":""}>v${esc(r.version)}${r.deployed?" · 当前":""}</option>`).join("")}
    </select></label>`;
  return `<div class="pickers flex wrap">${picker("before","基准版本",base)}${icon("arrow")}
    ${picker("after","目标版本",target)}${btn("compare","对比版本","","code")}</div>`;
}
function reviewHistory(name) {
  const rows=catalog.decisions.filter(r=>r.name===name);
  if(!rows.length)return "";
  return `<section class="panel"><h2>${icon("shield")}审核记录</h2>
    ${rows.map(r=>`<details class="decision-row"><summary>${r.decision==="approved"?tag("已批准"):tag("已退回","amber")}
      ${code("v"+r.version)} ${esc(returnReasons[r.reason])} ${original(r.note)} <small>${esc(r.happened)} UTC</small></summary>
      <p>${r.base_version?"基准 v"+esc(r.base_version):"首次发布"} · ${r.metric_checked?"已核验业务预期":"未填写业务预期"}
      ${r.breaking?" · 不兼容变更":""}</p>
      ${r.base_sha?`<p>基准 SHA-256 ${code(r.base_sha)}</p>`:""}<p>候选 SHA-256 ${code(r.sha256)}</p></details>`).join("")}</section>`;
}
function comparison(r) {
  const ref=(label,v)=>`<div class="version-ref"><small>${label}</small><b>${v?"v"+esc(v.version):"首次发布"}</b>
    ${v?code(v.sha256):""}</div>`;
  const show=value=>esc(typeof value==="string"?value:JSON.stringify(value,null,2));
  return `<div class="diff">
    <div class="compare-grid">${ref("基准版本",r.base)}${ref("目标版本",r.target)}</div>
    <div class="flex wrap">${r.base?tag(r.changes.length+" 项变化","blue"):""}
    ${r.breaking?tag("接口不兼容","red"):""}<small>比较产品定义，不含样本与清单内容</small></div>
    ${r.changes.map(c=>`<h3>${esc(c.label)}</h3><div class="compare-grid">
      <div><small>变更前</small><pre>${show(c.before)}</pre></div>
      <div><small>变更后</small><pre>${show(c.after)}</pre></div></div>`).join("")}
    ${r.base&&!r.changes.length?"<p>业务口径、查询、契约、授权和质量规则无变化。</p>":""}
    ${r.breaking?"<p class='danger'>调用约定已变化。原版本可能无法直接回滚，请先核对消费端迁移方案。</p>":""}
    </div>`;
}
function reviewDialog() {
  const r=preview.review;
  modal("审核发布",`<p>${esc(wizard.name)} · ${original(wizard.purpose)}</p>
    ${comparison(r)}
    ${r.changes.some(c=>c.key==="sql")?"":`<h3>查询 SQL</h3><pre>${esc(wizard.sql)}</pre>`}
    <p>唯一键 ${code(wizard.unique)} · 就绪状态 ${code(wizard.ready)} · 试跑 ${code(wizard.day+" / "+wizard.scope)}</p>
    <div class="flex wrap">${tag("契约测试通过")}
    ${expectation===""?tag("未核验业务预期","amber"):tag("符合业务预期 "+expectation)}
    ${tag("当前样本通过")}
    <span class="spacer"></span>${btn("return","退回修改","bare danger")}</div>
    ${r.breaking?'<label class="confirm"><input type="checkbox" id="breaking">已核对不兼容变更和回滚限制</label>':""}
    <label class="confirm"><input id="reviewed" type="checkbox" aria-label="已审核当前版本">已审核当前版本、测试及变更，同意在本机激活。</label>`,"publish","确认发布");
}
function backToEditor(){
  preview=null;
  wizard.confirmed=false;
  step=0;
  render();
  window.scrollTo(0,0);
}
async function reviewAction(a) {
  if(a==="edit-review")return backToEditor();
  if(a==="compare"){
    const {name}=product;
    const diff=await api("compare",{name,before:$("#before").value,after:$("#after").value});
    if(!wizard&&tab===2&&product.name===name)modal("版本对比",comparison(diff));
    return;
  }
  if(a==="view-diff")return modal("发布前对比",comparison(preview.review));
  if(a==="review")return reviewDialog();
  if(a==="return"){
    dialog.close();
    return modal("退回修改",`<p>保留当前表单与已发布版本，作废本次试跑凭证。修改后请重新试跑。</p>
      <label>退回原因<select id="reason" aria-label="退回原因"><option value="">请选择原因</option>
      ${Object.entries(returnReasons).map(([k,v])=>`<option value="${k}">${v}</option>`).join("")}</select></label>${noteInput()}`,"reject","确认退回");
  }
  if(a==="reject"){
    const reason=$("#reason").value;
    if(!reason){$("#reason").focus();return;}
    await api("reject",{spec:wizard,proof:preview.proof,expected:expectedValue(),reason,note:$("#note").value});
    dialog.close();
    backToEditor();
    toast("已退回 · "+returnReasons[reason]);
  }
}
