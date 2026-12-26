"""Offline interpreter for Python-validated ledger programs and DOM bindings."""

LEDGER_EDITOR = r"""
  // Round the binary float to nearest decimal, ties to even, like Python format.
  function fixedEven(value, digits) {
    if (!Number.isFinite(value) || !Number.isInteger(digits) || Math.abs(digits) > 30)
      throw Error('数值或精度超出离线编辑范围');
    const [mantissa, exponent] = Math.abs(value).toExponential(100).split('e');
    const n = BigInt(mantissa.replace('.', ''));
    const shift = Number(exponent) + digits - 100;
    const divisor = 10n ** BigInt(Math.max(0, -shift));
    let q = n * 10n ** BigInt(Math.max(0, shift)) / divisor;
    const twice = n % divisor * 2n;
    if (twice > divisor || (twice === divisor && q % 2n)) q++;
    const s = String(q).padStart(digits + 1, '0');
    return (value < 0 ? '-' : '') + (digits > 0 ? s.slice(0,-digits)+'.'+s.slice(-digits) : s+'0'.repeat(-digits));
  }

  function ledgerNumber(v, fmt) {
    if (typeof v !== 'number') return String(v ?? '');
    if (!fmt) return Number.isInteger(v) ? String(v) : fixedEven(v,2).replace(/\.?0+$/, '');
    const m = /^([+ -]?)(,?)(?:\.(\d+))?([f%d]?)$/.exec(fmt);
    if (!m) throw Error('格式 '+fmt+' 需要用插件重新渲染');
    const percent = m[4] === '%';
    const places = Number(m[3] ?? (percent || m[4]==='f' ? 6 : 0));
    let s = !m[4] && !m[3] ? String(v) : fixedEven(percent ? v*100 : v, places);
    if (m[2]) {
      const parts = s.split('.');
      parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      s = parts.join('.');
    }
    return (v>=0 && m[1]!=='-' ? m[1] : '') + s + (percent ? '%' : '');
  }

  function evaluateLedger(draft) {
    // Metadata comes in dependency order. Never evaluate user strings as code.
    const values = new Map();
    function compute(program) {
      if (typeof program === 'number') return program;
      const [op, ...args] = program;
      if (op === 'ref') {
        const n = values.get(args[0])?.raw;
        if (!Number.isFinite(n)) throw Error(args[0]+' 需要数值');
        return n;
      }
      const v = args.map(compute), [a,b] = v;
      switch (op) {
        case 'Add': return a+b;
        case 'Sub': return a-b;
        case 'Mult': return a*b;
        case 'Div': if (!b) throw Error('公式除数不能为零'); return a/b;
        case 'USub': return -a;
        case 'UAdd': return a;
        case 'abs': return Math.abs(a);
        case 'round': return Number(fixedEven(a,Math.trunc(b ?? 0)));
        case 'max': return Math.max(...v);
        case 'min': return Math.min(...v);
        default: throw Error('无法解析公式');
      }
    }
    for (const meta of ledgerMeta) {
      const item = draft[meta.id];
      const spec = item && typeof item === 'object' ? item : {value:item};
      const raw = meta.program ? compute(meta.program) : spec.value;
      if (meta.program && !Number.isFinite(raw)) throw Error('公式结果无效');
      let val = raw === meta.raw ? meta.value_str : ledgerNumber(raw,meta.format);
      if (!val && meta.status==='pending') val = '待补充';
      const display = val && !val.endsWith(meta.unit) ? val+meta.unit : val;
      values.set(meta.id, {...meta, raw, value_str:val, display, source:spec.source || '',
                          needs_review:Boolean(spec.needs_review)});
    }
    return values;
  }

  function expandLedger(obj, values) {
    if (Array.isArray(obj)) return obj.map(x => expandLedger(x,values));
    if (obj && typeof obj==='object')
      return Object.fromEntries(Object.entries(obj).map(([k,x])=>[k,expandLedger(x,values)]));
    if (typeof obj!=='string') return obj;
    const exact = /^@([\w\u4e00-\u9fff-]+)(?:\.(raw|value))?$/.exec(obj.trim());
    if (exact && values.has(exact[1])) {
      const e = values.get(exact[1]);
      return exact[2]==='value' ? e.value_str : typeof e.raw==='number' ? e.raw : e.display;
    }
    return obj.replace(/\{\{\s*([\w\u4e00-\u9fff-]+)(?:\.(value|raw|source|label|unit|status))?\s*\}\}/g,
      (token,key,prop) => {
        const e = values.get(key);
        if (!e) return token;
        if (prop==='source') return e.source || '来源待补充';
        return e[prop==='value' ? 'value_str' : prop || 'display'] ?? '';
      });
  }

  // Pair marked original nodes with the inert copy before count-up animation runs.
  const boundNodes = [];
  if (initialPayload?.bindings) {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT);
    while (walker.nextNode()) {
      const marker = walker.currentNode, match = /^hs-bind:(\d+)$/.exec(marker.data);
      if (!match) continue;
      const el = marker.parentElement, peer = peers.get(el);
      const i = Array.from(el.childNodes).indexOf(marker)+1;
      const key=Number(match[1]), template=initialPayload.bindings[key];
      if (template && peer?.childNodes[i]?.nodeType===3)
        boundNodes.push({el,peer,i,key,template});
    }
  }

  function refreshLedger(draft) {
    const values = evaluateLedger(draft);
    const old = new Map(ledgerMeta.map(e=>[e.id,e]));
    const expand = x=>expandLedger(x, values);
    const pending = [];
    const data = initialPayload.data, bridge = window.__hsDeck;
    // Validate the entire transaction before writing any visible or saved node.
    if (deck) document.querySelectorAll('.slide').forEach((sl,idx)=>{
      const index = dataSlideIndexOf(sl);
      const page = index<0 ? {notes:data.cover_notes} : data.slides[index];
      if (!page) return;
      if (bridge?.notesAllowed && isBound(page.notes) && bridge.getNote(idx)===expandLedger(page.notes,old)) {
        pending.push(()=>{
          bridge.setNote(idx,expand(page.notes));
          if (bridge.cur()===idx) noteField.value=bridge.getNote(idx);
        });
      }
      if (page.calculate==='roi') {
        const base=expand(page.cost), end=expand(page.benefit);
        if (!Number.isFinite(base) || base<=0 || !Number.isFinite(end)) throw Error('ROI 成本必须为正，收益须为数值');
        const num=sl.querySelector('.biz-num'), txt=ledgerNumber((end-base)/base,'+.1%');
        pending.push(()=>{num.textContent=peers.get(num).textContent=txt;});
      }
      if (sl.querySelector('.biz-bars') && (isBound(page.unit) ||
          page.items?.some(it=>isBound(it.value)||isBound(it.title)))) {
        const state=getSlideChartState(sl);
        state.rows.forEach((r,i)=>{
          const item=page.items[i];
          if (isBound(item?.value)) r.value=expand(item.value);
          if (isBound(item?.title)) r.label=expand(item.title);
          if (!Number.isFinite(r.value) || r.value<0 || (!i && page.calculate==='change' && !r.value))
            throw Error('条形图数值无效或基线为零');
        });
        state.unit=expand(state.unit);
        pending.push(()=>redrawBizBars(state));
      }
      const spec=chartDrafts.get(index) || page.chart || page.diagram;
      if (spec) {
        const next=expand(spec);
        if (JSON.stringify(next)!==JSON.stringify(expandLedger(spec,old))) {
          const items=next.items || next.stages;
          const svg=sl.querySelector('.slide-body svg');
          if (!items || !svg?.querySelector('rect.anim-bar-x,rect.anim-bar-y') ||
              (next.target != null && !Number.isFinite(next.target)) ||
              ![640,860].includes(svg.viewBox.baseVal.width) || !items.every(it=>Number.isFinite(it.value)) ||
              (next.type && !['bar','column','horizontal-bar','vertical-bar'].includes(next.type)))
            throw Error('该图表需要用插件更新账本并重新渲染');
          pending.push(()=>redrawSvgBarIfApplicable(sl,next,items));
        }
      }
    });
    for (const {el,peer,i,template} of boundNodes) {
      if (!el.isConnected || el.dataset.hsEdited || !peer.childNodes[i] || el.closest('.biz-bar')) continue;
      const txt=String(expand(template));
      pending.push(()=>{
        peer.childNodes[i].data=txt;
        if (el.matches('.kpi-value')) {
          el.dataset.raw=txt;
          el.textContent=txt;
          if (el.matches('.dh-value')) {
            const sl=el.closest('.slide'), wm=sl.querySelector('.dh-watermark');
            if (wm && !data.slides[dataSlideIndexOf(sl)]?.watermark)
              wm.textContent=peers.get(wm).textContent=txt.replace(/[^0-9.]/g,'').slice(0,6);
          }
        } else if (el.childNodes[i]?.nodeType===3) el.childNodes[i].data=txt;
      });
    }
    pending.forEach(write=>write());
    if (isBound(data.title)) document.title=source.querySelector('title').textContent=expand(data.title);
    factsDraft=draft;
    ledgerMeta=Array.from(values.values());
  }
"""
