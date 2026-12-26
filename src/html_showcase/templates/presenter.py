"""Standalone Speaker / Presenter View HTML template (dual-preview, dynamic targetSec & isolated BroadcastChannel)."""

PRESENTER_VIEW_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>演讲者视图 · Speaker View</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #08101D; color: #E9F0F8; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif; overflow-y: auto; }
  .pv-wrap { padding: 20px 24px 26px; display: flex; flex-direction: column; min-height: 100vh; }
  .pv-top { display: flex; justify-content: space-between; align-items: center; font-size:12px; letter-spacing: .1em; font-weight: 700; color: #7FA3C4; }
  .pv-top-right { display: flex; align-items: center; gap: 10px; }
  .pv-step-badge { font-family: "JetBrains Mono", "SF Mono", Menlo, monospace; font-size:11.5px; color: #38BDF8; background: rgba(56,189,248,0.14); border: 1px solid rgba(56,189,248,0.35); padding: 1.5px 8px; border-radius: 999px; display: none; }
  .pv-page { font-family: "JetBrains Mono", "SF Mono", Menlo, monospace; font-size:14px; color: #E9F0F8; }
  .pv-progress { height: 3px; background: #1E3350; margin: 10px 0 18px; border-radius: 2px; overflow: hidden; }
  .pv-progress i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, #38BDF8, #4FD1C5); transition: width .26s cubic-bezier(.22,1,.36,1); }
  .pv-eyebrow { font-family: "JetBrains Mono", "SF Mono", Menlo, monospace; font-size:12px; font-weight: 700; letter-spacing: .09em; color: #4FD1C5; margin-bottom: 5px; }
  h1 { font-size:22px; line-height: 1.35; font-weight: 700; letter-spacing: -.01em; margin-bottom: 14px; }
  .pv-previews { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 14px; align-items: start; margin-bottom: 6px; }
  .pv-prev-col { display: flex; flex-direction: column; }
  .pv-prev-tag { font-size:11.5px; font-weight: 700; letter-spacing: .06em; color: #7FA3C4; margin-bottom: 5px; display: flex; justify-content: space-between; }
  .pv-preview { position: relative; width: 100%; aspect-ratio: 16 / 9; background: #040811; border: 1px solid #22395A; border-radius: 6px; overflow: hidden; cursor: crosshair; }
  .pv-preview.pv-next-box { cursor: default; opacity: 0.9; border-style: dashed; }
  .pv-preview iframe { position: absolute; left: 0; top: 0; width: 1280px; height: 720px; border: 0; transform-origin: left top; pointer-events: none; }
  .pv-next-empty { position: absolute; inset: 0; display: none; align-items: center; justify-content: center; font-size: 12.5px; color: #53708F; font-family: "JetBrains Mono", "SF Mono", Menlo, monospace; letter-spacing: .06em; }
  .pv-label { font-size:12px; font-weight: 700; letter-spacing: .08em; color: #7FA3C4; margin: 14px 0 7px; display: flex; justify-content: space-between; }
  .pv-label span { color: #4FD1C5; }
  .pv-notes { background: #101E33; border: 1px solid #22395A; border-left: 3px solid #4FD1C5; border-radius: 6px; padding: 13px 16px; font-size:14px; line-height: 1.72; white-space: pre-line; color: #DCE8F5; }
  .pv-next { margin-top: 12px; border-top: 1px solid #22395A; padding-top: 2px; }
  .pv-next .pv-label { margin-top: 10px; }
  .pv-next #pvNext { font-size:13.5px; color: #A9C2DC; line-height: 1.48; font-weight: 600; }
  .pv-bottom { margin-top: 16px; display: flex; align-items: flex-end; justify-content: space-between; border-top: 1px solid #22395A; padding-top: 12px; }
  .pv-timer { font-family: "JetBrains Mono", "SF Mono", "Helvetica Neue", monospace; font-size:38px; font-weight: 700; letter-spacing: .02em; }
  .pv-meta { display: flex; flex-direction: column; gap: 4px; text-align: right; font-size:12.5px; color: #7FA3C4; }
  .pv-hint { margin-top: 14px; font-size:12px; color: #53708F; line-height: 1.58; }
  .pv-points { list-style: none; margin: 0; padding: 0; }
  .pv-points li { position: relative; padding-left: 16px; font-size:13.5px; line-height: 1.62; color: #C6D9EC; margin-bottom: 4px; }
  .pv-points li::before { content: ""; position: absolute; left: 0; top: 8px; width: 5px; height: 5px; border-radius: 50%; background: #4FD1C5; }
  .pv-next-notes { font-size:12.5px; color: #7FA3C4; line-height: 1.58; margin-top: 5px; max-height: 88px; overflow: hidden; white-space: pre-line; }
  .pv-delta { font-size:13px; font-weight: 700; }
  .pv-delta.over { color: #FBBF24; }
  .pv-delta.ok { color: #4FD1C5; }
  .pv-controls { display: flex; gap: 8px; margin-top: 12px; }
  .pv-controls button { flex: 1; background: #132238; border: 1px solid #22395A; color: #DCE8F5; border-radius: 5px; padding: 8px 4px; font-size:13px; font-family: inherit; cursor: pointer; transition: background .18s ease, border-color .18s ease; }
  .pv-controls button:hover, .pv-controls button.is-active { background: #1B3150; border-color: #4FD1C5; color: #4FD1C5; }
  .pv-agenda { margin-top: 12px; border-top: 1px solid #22395A; padding-top: 4px; }
  .pv-agenda-list { max-height: 172px; overflow-y: auto; }
  .pv-agenda-item { display: flex; gap: 10px; width: 100%; text-align: left; background: transparent; border: none; border-bottom: 1px solid #17283F; color: #9FB8D2; padding: 7px 4px; font-size:13px; font-family: inherit; cursor: pointer; }
  .pv-agenda-item:hover { color: #E9F0F8; }
  .pv-agenda-item.active { color: #4FD1C5; }
  .pv-agenda-num { font-family: "JetBrains Mono", "SF Mono", Menlo, monospace; color: #53708F; flex-shrink: 0; }
  .pv-agenda-item.active .pv-agenda-num { color: #4FD1C5; }
</style></head><body>
<div class="pv-wrap">
  <div class="pv-top">
    <span>SPEAKER VIEW · 演讲者控台</span>
    <div class="pv-top-right"><span class="pv-step-badge" id="pvStep"></span><span class="pv-page" id="pvPage">-- / --</span></div>
  </div>
  <div class="pv-progress"><i id="pvProg"></i></div>
  <div class="pv-eyebrow" id="pvEyebrow"></div>
  <h1 id="pvTitle"></h1>
  <div class="pv-previews">
    <div class="pv-prev-col">
      <div class="pv-prev-tag"><span>当前投屏画面</span><span style="color:#4FD1C5;">悬停指激光 · 点击聚光</span></div>
      <div class="pv-preview" id="pvPreview"><iframe id="pvFrame" title="当前页预览"></iframe></div>
    </div>
    <div class="pv-prev-col">
      <div class="pv-prev-tag"><span>下一页画面预览</span><span id="pvNextTag">NEXT</span></div>
      <div class="pv-preview pv-next-box" id="pvNextPreview">
        <iframe id="pvNextFrame" title="下一页预览"></iframe>
        <div class="pv-next-empty" id="pvNextEmpty">END OF DECK · 已是最后一页</div>
      </div>
    </div>
  </div>
  <div class="pv-label">本页要点 <span id="pvTime"></span></div>
  <ul class="pv-points" id="pvPoints"></ul>
  <div class="pv-label">本页演讲备注</div>
  <div class="pv-notes" id="pvNotes"></div>
  <div class="pv-next"><div class="pv-label">下一页衔接提示</div><div id="pvNext"></div><div class="pv-next-notes" id="pvNextNotes"></div></div>
  <div class="pv-bottom">
    <div class="pv-timer" id="pvTimer">00:00</div>
    <div class="pv-meta"><span id="pvStatus">计时未开始</span><span id="pvTarget">全场目标 45:00</span><span class="pv-delta" id="pvDelta"></span></div>
  </div>
  <div class="pv-controls">
    <button type="button" data-action="prev">← 上一步/页</button>
    <button type="button" data-action="next">下一步/页 →</button>
    <button type="button" data-action="timer">计时 T</button>
    <button type="button" data-action="blackout" id="pvBlackBtn">黑屏 B</button>
    <button type="button" data-action="reset">归零</button>
  </div>
  <div class="pv-agenda"><div class="pv-label">议程 / 目录快跳</div><div class="pv-agenda-list" id="pvAgenda"></div></div>
  <div class="pv-hint">观众屏保持纯净全屏；本窗口支持 ←/→ 推进步骤与翻页、T 启停计时、B/. 一键黑屏控场。</div>
</div>
<script>
(function(){
  var $ = function(id){ return document.getElementById(id); };
  function fmt(s){ s=Math.max(0, s||0); var m=Math.floor(s/60), x=s%60; return (m<10?'0':'')+m+':'+(x<10?'0':'')+x; }
  function budgetSec(str){
    if(!str) return 0;
    var m = String(str).match(/(\d+(?:\.\d+)?)\s*(小时|分钟|分|秒|min|h|s)/i);
    if(!m) return 0;
    var u = m[2];
    var mult = /小时|h/i.test(u) ? 3600 : (/秒|s/i.test(u) ? 1 : 60);
    return Math.round(parseFloat(m[1]) * mult);
  }
  var pvSeq = 0;
  var channelName = window.__HS_CHANNEL_NAME || 'html-showcase-presenter';
  var targetSec = 2700;
  function pvPost(msg){
    /* Both channels deliver the same object; the deck side de-duplicates by id. */
    msg.__hsMsgId = 'pv:' + (++pvSeq);
    try { if(window.opener && !window.opener.closed) window.opener.postMessage(msg, '*'); } catch(err){}
    try { if(window.__pvBc) window.__pvBc.postMessage(msg); } catch(err){}
  }
  function send(action, idx){
    var msg = {type:'control', action:action};
    if(idx != null) msg.idx = idx;
    pvPost(msg);
  }
  var lastState = null;
  var seenStateIds = [];
  function paintTimer(sec, running, slideSec, tSec){
    if(typeof tSec === 'number' && tSec > 0){
      targetSec = tSec;
      $('pvTarget').textContent = '全场目标 ' + fmt(targetSec);
    }
    sec = sec || 0;
    $('pvTimer').textContent = fmt(sec);
    $('pvTimer').style.color = sec >= targetSec ? '#FBBF24' : '#E9F0F8';
    $('pvStatus').textContent = running ? '计时中' : '已暂停 / 未开始';
    var b = budgetSec(lastState && lastState.time);
    var d = $('pvDelta');
    if(b > 0){
      var delta = (slideSec || 0) - b;
      d.className = 'pv-delta ' + (delta > 0 ? 'over' : 'ok');
      d.textContent = delta > 0 ? ('本页超时 ' + fmt(delta)) : ('本页剩余 ' + fmt(-delta));
    } else { d.className = 'pv-delta'; d.textContent = ''; }
  }
  function paint(d){
    if(!d) return;
    if(d.__hsMsgId){
      if(seenStateIds.indexOf(d.__hsMsgId) !== -1) return;
      seenStateIds.push(d.__hsMsgId);
      if(seenStateIds.length > 40) seenStateIds.shift();
    }
    if(d.type==='tick'){ paintTimer(d.sec, d.running, d.slideSec, d.targetSec); return; }
    if(d.type && d.type!=='state') return;
    lastState = d;
    $('pvPage').textContent = ('0'+(d.cur+1)).slice(-2) + ' / ' + ('0'+d.total).slice(-2);
    $('pvProg').style.width = (((d.cur+1)/d.total)*100).toFixed(1)+'%';
    var sb = $('pvStep');
    if(sb){
      if(d.stepTotal && d.stepTotal > 1){
        sb.style.display = 'inline-block';
        sb.textContent = 'STEP ' + d.stepCur + '/' + d.stepTotal;
      } else { sb.style.display = 'none'; }
    }
    var bb = $('pvBlackBtn');
    if(bb) bb.classList.toggle('is-active', !!d.blackout);
    $('pvEyebrow').textContent = d.eyebrow || '';
    $('pvTitle').textContent = d.title || '';
    $('pvNotes').textContent = d.notes || '（本页无演讲备注）';
    $('pvNext').textContent = d.nextTitle || (d.hasNext === false ? '（已是最后一页）' : (d.hasNext ? '（下一页）' : '（已是最后一页）'));
    $('pvNextNotes').textContent = d.nextNotes || '';
    $('pvTime').textContent = d.time ? ('建议时长 ' + d.time) : '';
    var ul = $('pvPoints'); ul.innerHTML = '';
    (d.points||[]).forEach(function(p){ var li=document.createElement('li'); li.textContent=p; ul.appendChild(li); });
    if(!ul.children.length){ var li=document.createElement('li'); li.textContent='（本页无要点，见下方备注）'; ul.appendChild(li); }
    if(d.agenda){
      var box = $('pvAgenda'); box.innerHTML = '';
      d.agenda.forEach(function(a){
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'pv-agenda-item' + (a.idx === d.cur ? ' active' : '');
        var num = document.createElement('span'); num.className = 'pv-agenda-num';
        num.textContent = ('0'+(a.idx+1)).slice(-2);
        var txt = document.createElement('span'); txt.textContent = a.title;
        b.appendChild(num); b.appendChild(txt);
        (function(i){ b.addEventListener('click', function(){ send('jump', i); }); })(a.idx);
        box.appendChild(b);
      });
    }
    paintTimer(d.sec, d.running, d.slideSec, d.targetSec);
    paintPreview(d);
  }
  /* Live thumbnails of current & next slides */
  var deckCss = '', lastPreviewKey = '', lastNextCur = -2;
  function sizePreview(){
    [['pvPreview','pvFrame'],['pvNextPreview','pvNextFrame']].forEach(function(pair){
      var box = $(pair[0]), fr = $(pair[1]);
      if(!box || !fr) return;
      var w = box.clientWidth || 220;
      fr.style.transform = 'scale(' + (w / 1280) + ')';
    });
  }
  function buildSlideSrcdoc(htmlFrag, showAllSteps){
    var extra = showAllSteps ? '.step-fragment,.step-fragment.step-hidden{opacity:1!important;transform:none!important}' : '';
    return '<!DOCTYPE html><html><head><meta charset="utf-8"><style>' + deckCss +
      '</style><style>html,body{margin:0;overflow:hidden}.deck-stage{box-shadow:none!important}' +
      '.slide{opacity:1!important;transform:none!important;pointer-events:auto!important}' + extra + '</style></head>' +
      '<body><div class="deck-stage">' + htmlFrag + '</div></body></html>';
  }
  function paintPreview(d){
    var fr = $('pvFrame'), nfr = $('pvNextFrame'), nEmpty = $('pvNextEmpty');
    if(!fr) return;
    if(d.css && !deckCss) deckCss = d.css;
    if(!deckCss || !d.slideHTML) return;
    var pageKey = d.cur + ':' + (d.colorMode || '');
    var key = pageKey + ':' + (d.stepCur || 0);
    if(lastPreviewKey !== key){
      lastPreviewKey = key;
      fr.srcdoc = buildSlideSrcdoc(d.slideHTML, false);
    }
    if(nfr && lastNextCur !== pageKey){
      lastNextCur = pageKey;
      if(d.hasNext && d.nextSlideHTML){
        nfr.style.display = 'block';
        if(nEmpty) nEmpty.style.display = 'none';
        nfr.srcdoc = buildSlideSrcdoc(d.nextSlideHTML, true);
      } else {
        nfr.style.display = 'none';
        if(nEmpty) nEmpty.style.display = 'flex';
      }
    }
    sizePreview();
  }
  function pvPoint(e){
    var r = $('pvPreview').getBoundingClientRect();
    return { x: Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)), y: Math.max(0, Math.min(1, (e.clientY - r.top) / r.height)) };
  }
  var pvBox = $('pvPreview');
  if(pvBox){
    pvBox.addEventListener('mousemove', function(e){ var p = pvPoint(e); pvPost({type:'laser', x:p.x, y:p.y}); });
    pvBox.addEventListener('mouseleave', function(){ pvPost({type:'laser-off'}); });
    pvBox.addEventListener('click', function(e){ var p = pvPoint(e); pvPost({type:'spot', x:p.x, y:p.y}); });
  }
  window.addEventListener('resize', sizePreview);
  window.addEventListener('keydown', function(e){
    if(e.metaKey || e.ctrlKey || e.altKey) return;
    if(e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ' || e.key === 'Enter'){ e.preventDefault(); send('next'); }
    else if(e.key === 'ArrowLeft' || e.key === 'PageUp'){ e.preventDefault(); send('prev'); }
    else if(e.key === 't' || e.key === 'T'){ send('timer'); }
    else if(e.key === 'b' || e.key === 'B' || e.key === '.'){ send('blackout'); }
  });
  sizePreview();
  document.querySelectorAll('.pv-controls button').forEach(function(b){
    b.addEventListener('click', function(){ send(b.getAttribute('data-action')); });
  });
  window.addEventListener('message', function(e){ paint(e.data); });
  try { window.__pvBc = new BroadcastChannel(channelName); window.__pvBc.onmessage = function(e){ paint(e.data); }; } catch(err){}
  window.addEventListener('beforeunload', function(){
    pvPost({type:'presenter-closed'});
  });
  pvPost({type:'presenter-ready'});
})();
</script>
</body></html>"""
