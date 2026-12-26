"""Recoverable local snapshots. Never load stored HTML into the live document."""

DRAFT_EDITOR = r"""
  const draftToggle=$('#autosave'), draftInfo=$('#draftInfo'), recover=$('#recover'), discard=$('#discard');
  let draftKey, draftTimer, owned=false, previous=false;
  // Distinguish regenerated documents with identical filenames and different source data.
  function keyForDraft() {
    let h=2166136261;
    const raw=srcTagInit?.textContent || source.outerHTML;
    for (let i=0;i<raw.length;i++) h=Math.imul(h^raw.charCodeAt(i),16777619);
    return 'hs-draft-v1:'+location.pathname+':'+(h>>>0);
  }
  function draftStatus(message,exists) {
    draftInfo.textContent=message;
    recover.hidden=discard.hidden=!exists;
  }
  function draftError() {
    draftStatus('存储不可用或空间不足，请另存 HTML',previous || owned);
  }
  function clearDraft() {
    clearTimeout(draftTimer);
    try {
      localStorage.removeItem(draftKey);
      previous=owned=false;
      draftStatus('草稿已清除',false);
    } catch (_) {draftError();}
  }
  function storeDraft() {
    clearTimeout(draftTimer);
    if (!draftToggle.checked || previous || !draftKey) return;
    if (!dirty() && noteBefore===null) {
      if (owned) clearDraft();
      return;
    }
    try {
      const html=snapshotHtml();
      const at=new Date().toLocaleTimeString();
      localStorage.setItem(draftKey,JSON.stringify({html,at}));
      owned=true;
      draftStatus('已存本机 '+at,true);
    } catch (_) {draftError();}
  }
  function queueDraft() {
    clearTimeout(draftTimer);
    if (!draftToggle.checked || previous) return;
    draftTimer=setTimeout(storeDraft,600);
  }
  function initDraft() {
    draftKey=keyForDraft();
    draftToggle.checked=location.protocol==='file:';
    try {
      const item=JSON.parse(localStorage.getItem(draftKey));
      if (item?.html) {
        previous=true;
        draftStatus('发现旧草稿，清除后可续存',true);
        open.textContent='✎ 编辑与排版 · 有草稿';
      }
    } catch (_) {draftError();}
  }
  recover.onclick=()=>{
    try {
      const item=JSON.parse(localStorage.getItem(draftKey));
      if (!item?.html) return clearDraft();
      downloadBlob(new Blob([item.html],{type:'text/html;charset=utf-8'}),'-恢复草稿.html');
      draftInfo.textContent='请打开下载的草稿副本';
    } catch (_) {draftError();}
  };
  discard.onclick=()=>{clearDraft(); if(dirty()) queueDraft();};
  draftToggle.onchange=()=>{
    if (draftToggle.checked) queueDraft();
    else {clearTimeout(draftTimer); if (!previous) clearDraft();}
  };
  noteField.addEventListener('input',queueDraft);
  window.addEventListener('pagehide',storeDraft);
  document.addEventListener('visibilitychange',()=>{if(document.hidden) storeDraft();});
"""
