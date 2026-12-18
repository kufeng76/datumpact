"use strict";
const teamRoles={
  admin:["管理员","管理成员、原有工作台和本机部署"],
  developer:["数据开发","编辑自己的草稿，验证并提交审核"],
  reviewer:["业务审核","审阅候选，退回修改或批准发布"],
  operator:["平台运维","监控运行、确认异常、停用与回滚"],
  consumer:["数据消费","查询指定产品的单个授权范围"]
};
let teamPage="", members=[], reviewId=null;
const isRole=role=>catalog.session.role===role;

function configureSession(){
  const {name,role}=catalog.session;
  $("#account").textContent=name+" · "+teamRoles[role][0];
  $("#studio").hidden=!["admin","developer"].includes(role);
  $("#monitor").hidden=!["admin","operator"].includes(role);
  $("#members").hidden=role!=="admin";
  $("#queue").hidden=!["reviewer","developer","admin"].includes(role);
  $('[data-action="new"]').hidden=$("#studio").hidden;
  for(const el of document.querySelectorAll(".side-head,.search,#products"))el.hidden=!catalog.products.length;
  $(".help").hidden=role!=="admin";
}
function signOut(){
  dirty=false;
  sessionStorage.removeItem("dpr-key");
  document.body.hidden=true;
  location.reload();
}
function teamHome(page,heading){
  resetEditor();
  wizard=null;
  teamPage=page;
  document.body.classList.remove("open");
  sidebar();
  $("#crumb").innerHTML=`Studio <span>/</span> <b>${heading}</b>`;
  window.scrollTo(0,0);
}
const teamDate=t=>new Date(t).toLocaleString("zh-CN");
async function showMembers(){
  const [list,latest]=await Promise.all([api("members"),api("catalog")]);
  catalog=latest;
  members=list.items;
  teamHome("members","成员与权限");
  main.innerHTML=`<div class="flex wrap"><h1>成员与权限</h1><span class="spacer"></span>
    ${btn("team-members","刷新","","refresh")}${btn("team-add","添加成员","primary","add")}</div>
    <p>每位成员使用独立密钥。更改授权会立即停用旧密钥，并撤回该成员的待审提交。</p>
    <div class="role-grid">${Object.entries(teamRoles).slice(1).map(([role,[label,help]],i)=>`<section class="panel">
      <div class="flex"><div class="role-icon">${icon(["code","shield","pulse","db"][i])}</div>
      <b>${label}</b><span class="spacer"></span><strong>${members.filter(m=>m.role===role).length}</strong></div>
      <p>${help}</p></section>`).join("")}</div>
    <section class="panel"><h2>有效成员 ${tag(members.length,"blue")}</h2>
      ${members.map((m,i)=>`<div class="member-row"><b>${esc(m.name)}</b>
        <div>${tag(teamRoles[m.role][0],"blue")}</div>
        <small>${m.product?esc(m.product+" · "+m.scope):teamRoles[m.role][1]}</small>
        <div class="flex">${btn("team-edit-"+i,"更改授权") }${btn("team-revoke-"+i,"撤销","bare danger")}</div>
      </div>`).join("")||"<p>当前仅管理员可登录。添加成员后，请单独交付密钥。</p>"}</section>
    <section class="panel"><h2>授权记录 <small>最近 100 条 · 管理员操作</small></h2>
      ${list.history.map(h=>`<div class="team-event"><span>${esc(h.name)}</span>
        <small>${({create:"添加成员",update:"更改授权",revoke:"撤销访问"})[h.action]} · ${teamRoles[h.role][0]} · r${h.revision}</small>
        <small>${esc(h.happened)} UTC</small></div>`).join("")||"<p>暂无记录</p>"}</section>`;
}
function memberDialog(i){
  const m=members[i]||{};
  const products=catalog.products.filter(p=>p.deployed);
  modal(m.name?"更改授权":"添加成员",`<div class="member-form">
    <label>成员标识<input id="member-name" placeholder="例如 lin.dev" maxlength="32" value="${esc(m.name)}" ${m.name?"disabled":""}></label>
    <small>小写字母开头，可用数字、点、短横线和下划线。撤销后标识保留。</small>
    <label>成员角色<select id="member-role">${Object.keys(teamRoles).slice(1).map(k=>optionFor(k,teamRoles[k][0],m.role)).join("")}</select></label>
    <p id="role-info"></p>
    <div id="member-access"><label>授权产品<select id="member-product">${products.map(p=>optionFor(p.name,p.name,m.product)).join("")}</select></label>
    <label>授权范围<select id="member-scope"></select></label></div>
    <p>${m.name?"签发后原密钥和待审提交立即失效。":""}新密钥只显示一次。</p></div>`,
    "team-issue-"+i,"签发密钥");
  const update=()=>{
    const r=$("#member-role").value;
    $("#role-info").textContent=teamRoles[r][1];
    $("#member-access").hidden=r!=="consumer";
    const p=products.find(p=>p.name===$("#member-product").value);
    $("#member-scope").innerHTML=(p?.grants||[]).map(g=>optionFor(g,g,m.scope)).join("");
    dialog.querySelector(".primary").disabled=r==="consumer"&&!p;
  };
  $("#member-role").onchange=$("#member-product").onchange=update;
  update();
}
async function issueKey(i){
  const m=members[i];
  const role=$("#member-role").value;
  const input={name:$("#member-name").value.trim(),role,revision:m?.revision};
  if(role==="consumer")Object.assign(input,{product:$("#member-product").value,scope:$("#member-scope").value});
  const issued=await api("member-save",input);
  dialog.close();
  dialog.innerHTML=`<h2>保存成员密钥</h2><p>${esc(input.name)} · ${teamRoles[role][0]}。关闭后无法再次查看，请安全保管。</p>
    <pre id="issued-key">${esc(issued.key)}</pre><div class="actions">${btn("team-copy","复制密钥","","copy")}${btn("team-done","已保存密钥","primary")}</div>`;
  dialog.showModal();
}
let decisionsById=new Map();
async function showQueue(){
  const {pending,decisions}=await api("queue");
  teamHome("queue","审核协作");
  const mine=isRole("developer");
  decisionsById=new Map(decisions.map(d=>[d.seq,d]));
  main.innerHTML=`<div class="flex wrap"><h1>${mine?"我的提审":"审核协作"}</h1><span class="spacer"></span>${btn("team-queue","刷新列表","","refresh")}</div>
    <p>${mine?"每个产品可保留一个待审版本。":"请核对提交人、口径、质量检查和版本差异。"}待审内容仅在本次服务运行期间保留，重启后需重新试跑并提审。</p>
    <section class="panel"><h2>待审核 ${tag(pending.length,"amber")}</h2>
    ${pending.map(p=>`<div class="team-event"><b>${esc(p.name)} · v${esc(p.version)}</b>
      <small>${esc(p.author)} · ${teamDate(p.submitted)}</small>
      ${mine?btn("team-withdraw-"+p.id,"撤回提审"):btn("team-review-"+p.id,"审核候选","primary","shield")}</div>`).join("")||"<p>暂无待审版本</p>"}</section>
    <section class="panel"><h2>审核记录 <small>最近 100 条</small></h2>
    ${decisions.map(d=>`<div class="team-event"><div>${d.decision==="approved"?tag("已批准"):tag("已退回","amber")} ${esc(d.name)} · v${esc(d.version)}
      ${esc(returnReasons[d.reason])}
      ${d.note?`<p class="feedback">${esc(d.note)}</p>`:""}
      ${mine&&d.draft_id&&d.decision==="returned"?btn("team-draft-"+d.seq,"打开退回草稿","bare link"):""}</div><small>${esc(d.author||"历史记录")} → ${esc(d.reviewer||"未记录")}</small>
      <small>${esc(d.happened)} UTC</small></div>`).join("")||"<p>暂无审核记录</p>"}</section>`;
}
async function inspectCandidate(id){
  const r=await api("candidate",{id});
  reviewId=id;
  modal("审核候选",`<p>${esc(r.author)} 提交 · ${esc(r.name)}<br>${esc(r.purpose)}</p>
    ${comparison(r.review)}
    <h3>候选 SQL</h3><pre>${esc(r.sql)}</pre>
    <p>${r.profile==="project"?"部门范围":"模拟范围 S001–S007"} · 唯一键 ${code(r.unique)} · 就绪状态 ${code(r.ready)}</p>
    <div class="flex wrap">${tag("契约测试 "+(r.tests-Number(r.metric_checked))+" 项通过")}${r.metric_checked?tag("已核验业务预期"):tag("未核验业务预期","amber")}
    ${tag("当前样本通过")}
    <span class="spacer"></span>${btn("team-return","退回修改","bare danger")}</div>
    ${r.review.breaking?'<label class="confirm"><input type="checkbox" id="breaking">已核对不兼容变更和回滚限制</label>':""}
    <label class="confirm"><input type="checkbox" id="reviewed" aria-label="已审核当前版本">已审核当前版本、测试及变更，同意在本机激活。</label>`,"team-approve","确认发布");
  dialog.querySelector(".primary").disabled=true;
}
async function teamAction(a){
  const index=Number(a.split("-").at(-1));
  if(a.startsWith("team-draft-")){
    const d=decisionsById.get(index);
    const {spec,...ref}=await api("open",{id:d.draft_id});
    if(ref.revision!==d.draft_revision||spec.name!==d.name||spec.version!==d.version)
      return modal("草稿已更新","<p>此记录对应的草稿已被修改，请在 Studio 工作台核对最新定义。</p>");
    return enterEditor(spec,ref,null,[returnReasons[d.reason],d.note].filter(Boolean).join(" · "));
  }
  if(a==="team-members")return showMembers();
  if(a==="team-queue")return showQueue();
  if(a==="team-logout")return signOut();
  if(a==="team-add")return memberDialog("new");
  if(a.startsWith("team-edit-"))return memberDialog(index);
  if(a.startsWith("team-issue-"))return issueKey(a.slice("team-issue-".length));
  if(a==="team-copy"){
    await navigator.clipboard.writeText($("#issued-key").textContent);
    dialog.querySelector('[data-action="team-copy"]').textContent="已复制";
    return;
  }
  if(a==="team-done"){
    dialog.replaceChildren();dialog.close();
    return showMembers();
  }
  if(a.startsWith("team-revoke-"))return modal("撤销访问",`<p>${esc(members[index].name)} 的密钥和待审提交将立即失效。已发布的产品及审核记录会保留。</p>`,"team-confirm-"+index,"确认撤销");
  if(a.startsWith("team-confirm-")){
    const {name,revision}=members[index];
    await api("member-revoke",{name,revision});
    dialog.close();return showMembers();
  }
  if(a==="team-submit")return modal("提交审核",`<p>${esc(wizard.name)} · v${esc(wizard.version)} 将提交业务审核。样本和清单在服务内存中暂存，批准后用于本机沙箱。为便于退回修改，将同时保存一份不含样本的草稿。</p>`,"team-send","确认提审");
  if(a==="team-send"){
    const spec={...wizard,csv:"",manifest:"",confirmed:false};
    draftRef=await api("save",{spec,...draftRef});
    await api("submit",{spec:wizard,proof:preview.proof,expected:expectedValue(),draft:draftRef});
    dialog.close();return showQueue();
  }
  if(a.startsWith("team-withdraw-")){
    await api("withdraw",{id:a.slice("team-withdraw-".length)});
    return showQueue();
  }
  if(a.startsWith("team-review-"))return inspectCandidate(a.slice("team-review-".length));
  if(a==="team-return"){
    dialog.close();
    modal("退回修改",`<label>退回原因<select id="reason"><option value="">请选择原因</option>
      ${Object.entries(returnReasons).map(([k,v])=>optionFor(k,v)).join("")}</select></label>${noteInput()}`,"team-reject","确认退回");
    dialog.querySelector(".primary").disabled=true;
    return;
  }
  if(a==="team-approve"||a==="team-reject"){
    const body=a==="team-approve"?{reviewed:$("#reviewed").checked,accept_breaking:!!$("#breaking")?.checked}:{reason:$("#reason").value,note:$("#note").value};
    await api("decide",{id:reviewId,...body});
    dialog.close();return showQueue();
  }
}
