"use strict";
let library=false, draftRef=null, draftItems=[], dirty=false, suggestions=null;
let category="全部", candidate=null, returnInfo="";

function resetEditor(ref=null) {
  monitoring=null;
  teamPage="";
  candidate=null;
  expectation="";
  returnInfo="";
  repairing=false;
  draftRef=ref;
  dirty=false;
  suggestions=null;
  preview=null;
  mapping=null;
  library=false;
  step=0;
}
function enterEditor(spec, ref=null, choice=null, feedback="") {
  startChoice=choice;
  resetEditor(ref);
  returnInfo=feedback;
  wizard=spec;
  document.body.classList.remove("open");
  sidebar();
  render();
  window.scrollTo(0,0);
}
function markChanged() {
  dirty=true;
  wizard.confirmed=false;
  if($("#confirmed"))$("#confirmed").checked=false;
  suggestions=null;
  $("#suggestions")?.remove();
  if($("#saved"))$("#saved").textContent="未保存";
}
function canLeave() {
  return !dirty || confirm(localize("离开将丢失未保存的编辑，继续离开？"));
}
window.addEventListener("beforeunload",event=>{
  if(dirty){event.preventDefault();event.returnValue=true;}
});

async function studio(filter="全部") {
  const [latest, drafts]=await Promise.all([api("catalog"),api("drafts")]);
  catalog=latest;
  draftItems=drafts.items;
  resetEditor();
  wizard=null;
  library=true;
  category=filter;
  document.body.classList.remove("open");
  sidebar();
  $("#crumb").innerHTML="Studio <span>/</span> <b>产品目录</b>";
  main.innerHTML=`<div class="flex wrap"><h1>产品目录</h1><span class="spacer"></span>
    ${btn("blank","从 SQL 创建","primary","code")}</div>
    <div class="directory-tools flex wrap"><div id="filters" class="flex wrap"></div>
    <span class="spacer"></span><input type="search" aria-label="筛选目录" placeholder="搜索名称或产品标识" id="directory-search"></div>
    <section class="panel directory" id="entries"></section>
    <p>草稿仅保存在此工作区。重新打开后，请补充样本与独立清单，重新试跑并审核。</p>`;
  $("#directory-search").oninput=entries;
  entries();
  window.scrollTo(0,0);
}
function entries() {
  const query=$("#directory-search").value.trim().toLowerCase();
  const items=[
    ...draftItems.map(d=>({...d,label:d.purpose||"未命名草稿",state:"本地草稿"})),
    ...catalog.products.map(p=>({...p,label:title(p),state:p.deployed?"已发布":"已停用"}))
  ];
  const states=isRole("developer")?["全部","本地草稿"]:["全部","本地草稿","已发布","已停用"];
  $("#filters").innerHTML=states.map(k=>
    btn("filter-"+k,k,category===k?"chosen":"bare")).join("");
  const shown=items.filter(i=>(category==="全部"||category===i.state)&&
    (i.label+" "+(i.builtin||(!i.description&&!i.purpose)?english[i.label]:"")+" "+i.name+" "+i.version).toLowerCase().includes(query));
  $("#entries").innerHTML=`<div class="flex directory-head"><h2>${icon("box")}${category}</h2><span class="spacer"></span><small>${shown.length} 条记录</small></div>`+
    (shown.map(i=>`<div class="entry">
      <div class="mark ${i.id?"draft":symbol(i)}">${icon(i.id?"code":symbol(i))}</div>
      <div class="entry-title"><b>${i.builtin||(!i.description&&!i.purpose)?esc(i.label):original(i.label)}</b>${i.name?code(i.name):"<small>未设置标识</small>"}</div>
      <div class="entry-meta">${tag(i.state,i.id?"blue":i.deployed?"green":"gray")} ${code("v"+i.version)}
        ${i.id?`<small>${esc(i.updated)} UTC</small>`:""}</div>
      <div class="flex">${i.id?`${btn("open-"+i.id,"继续编辑","","code")}${btn("discard-"+i.id,"删除草稿","bare danger")}`:
      `<button data-product="${esc(i.name)}">查看产品 ${icon("arrow")}</button>`}</div>
    </div>`).join("")||'<p class="nothing">没有匹配的记录</p>');
}
function editorTools() {
  return `<div class="pair">
    <div class="field"><div class="flex"><label for="profile">沙箱授权类型</label></div>
    <select id="profile"><option value="station" ${wizard.profile==="station"?"selected":""}>模拟范围 · S001–S007</option>
      <option value="project" ${wizard.profile==="project"?"selected":""}>部门范围 · D01–D08</option></select></div>
    ${field("unique","唯一键候选（可自动识别）")}</div>
    <div class="flex wrap generate"><small>如需先查看或下载五份定义文件，可生成草案。也可直接解析 SQL。</small><span class="spacer"></span>
    ${btn("propose","生成 DPS 草案","","code")}</div>
    ${suggestions?`<div id="suggestions"><p>初始草案 · 已通过结构校验。请核对唯一键与清单状态，尚未试跑。</p>
      ${filePreview(suggestions)}
      ${btn("draft-zip","下载草案 ZIP","bare link","down")}</div>`:""}`;
}
function filePreview(files){
  return Object.entries(files).map(([name,text])=>`<details><summary>${esc(name)}</summary><pre>${esc(text)}</pre></details>`).join("");
}
function proposalInput(){
  const {sql,ddl,profile,unique,name,version,purpose,ready}=wizard;
  return {sql,ddl,profile,unique,name,version,purpose,ready};
}
async function proposeDraft(){
  const proposal=await api("propose",proposalInput());
  for(const k of ["name","purpose","unique"])if(!wizard[k])wizard[k]=proposal.spec[k];
  markChanged();
  return proposal.files;
}
async function studioAction(a) {
  if(a==="studio")return studio();
  if(a.startsWith("filter-")){category=a.slice(7);return entries();}
  if(a==="blank")return preset("custom","blank");
  if(a.startsWith("open-")){
    const {spec,...ref}=await api("open",{id:a.slice(5)});
    return enterEditor(spec,ref);
  }
  if(a.startsWith("discard-")){
    const item=draftItems.find(i=>i.id===a.slice(8));
    return modal("删除草稿",`<p>删除 ${esc(item.name||"未命名草稿")} 的编辑记录？已发布版本不受影响。</p>`,"delete-"+item.id,"确认删除");
  }
  if(a.startsWith("delete-")){
    const {id,revision}=draftItems.find(i=>i.id===a.slice(7));
    await api("discard",{id,revision});
    dialog.close();
    return studio(category);
  }
  if(!wizard)return;
  saveForm();
  if(a==="assistant"){
    const panel=$("#prompt");
    panel.hidden=!panel.hidden;
    if(!panel.hidden){providerHint();requestAnimationFrame(()=>$("#request")?.focus());}
    return;
  }
  if(a==="assist")return requestSuggestion();
  if(a==="accept"&&candidate&&dialog.open){
    dialog.close();
    if(repairing){
      wizard={...wizard,sql:candidate.spec.sql,unique:candidate.spec.unique,confirmed:false};
      repairing=false;
      candidate.files=null;
    }else{
      wizard={...candidate.spec,day:wizard.day||"2026-12-16",
        scope:wizard.scope||(wizard.profile==="project"?"D01":"S001")};
      expectation="";
    }
    markChanged();
    suggestions=candidate.files;
    candidate=null;
    render();
    $("#sql").scrollIntoView({block:"center"});
    return;
  }
  if(a==="save"||a==="duplicate"){
    const spec={...wizard,csv:"",manifest:"",confirmed:false};
    draftRef=await api("save",{spec,...(a==="save"?draftRef:null)});
    dirty=false;
    $(".editor-heading h1").textContent="编辑草稿";
    $("#saved").textContent="已保存 · r"+draftRef.revision;
    $("#duplicate").hidden=false;
    return toast("已保存定义。样本、清单内容和确认状态不随草稿保存。");
  }
  if(a==="propose"){
    suggestions=await proposeDraft();
    render();
    $("#suggestions").scrollIntoView({block:"center"});
  }
}

function assistantPanel() {
  return `<div class="assist">
    <div class="flex wrap">${btn("assistant","自然语言辅助","bare link","code")}
      <small>先填写表结构，再描述要统计的记录。</small></div>
    <div id="prompt" hidden>
      <div class="flex wrap"><label for="request">描述统计需求</label><span class="spacer"></span>
        <select id="provider" aria-label="生成方式"><option value="rules">离线规则</option>
        ${catalog.model?'<option value="model">本机模型 · Ollama</option>':""}</select></div>
      <textarea id="request" maxlength="1024" placeholder="按 received_on 和 warehouse 统计 phase 为 OK 的记录数"></textarea>
      <p id="provider-hint"></p>
      <div class="flex wrap"><small role="status" id="progress"></small><span class="spacer"></span>
      ${btn("assist","生成建议","primary","arrow")}</div>
    </div></div>`;
}
function providerHint(){
  $("#provider-hint").textContent=$("#provider").value==="model"?
    "只向本机 Ollama 提交需求、表名和字段类型。请勿输入凭据、真实数据或敏感内容。":
    "按 日期列 和 范围列 统计 条件列 为 值 的记录数。可省略条件，列名需与 DDL 一致。"+
    (catalog.model?"":" 启动时设置 DPR_OLLAMA_MODEL 可启用本机模型。");
  if(repairing)$("#provider-hint").textContent+=" 请重新描述正确的计数条件，不会提交旧 SQL、样本或预期值。";
}
async function requestSuggestion() {
  const {ddl,profile}=wizard;
  repairing=Boolean(wizard.sql.trim());
  const provider=$("#provider").value;
  $("#progress").textContent="正在生成并校验草案…";
  try {
    candidate=await api("assist",{ddl,profile,provider,request:$("#request").value});
  } finally {
    $("#progress").textContent="";
  }
  const s=candidate.spec;
  let impact="";
  if(repairing){
    const fixed=await api("adapt",{original:wizard.sql,candidate:s.sql,ddl});
    s.sql=fixed.sql;
    impact=`<p class="notice">保留原接口 · 请求 ${code(fixed.parameters.join(", "))}　输出 ${code(fixed.output)}</p>`;
  }
  modal("核对建议",`<p>${provider==="model"?"本机模型":"离线规则"} · 已通过结构校验，请核对统计条件。</p>
    ${impact}${repairing?`<b>当前 SQL</b><pre>${esc(wizard.sql)}</pre><b>建议 SQL</b>`:""}<pre>${esc(s.sql)}</pre>
    <p>唯一键 ${code(s.unique)}　清单状态 ${code(repairing?wizard.ready:s.ready)}</p>
    <p>${repairing?"只替换查询和唯一键。保留原样本、清单和预期值，需重新核实字段与口径并试跑。":"采用后将替换当前表单，清空样本与清单。已保存的记录保持原样，直到你再次保存。"}</p>`,
    "accept","采用建议");
}
