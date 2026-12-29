"""Local-only image tools. Cropping never modifies the original image file."""
PHOTO_UI = r"""
      <div class="row wrap" id="sideTools" hidden>
        <button id="addSide" type="button">＋ 添加右侧图片</button>
        <button id="removeSide" type="button" hidden>移除侧图</button>
        <small>保留原文，自动分栏</small>
      </div>
      <details id="photosPanel" hidden>
        <summary>图片 · 更换与裁切</summary>
        <div class="row wrap" id="photoSlots"></div>
        <div class="row" style="margin-top:8px">
          <button id="replacePhoto">选择图片</button>
          <input id="photoFile" type="file" accept="image/jpeg,image/png,image/webp,image/avif" hidden>
          <button id="photoReset">重置裁切</button>
          <label><input type="checkbox" id="reducePhoto" checked> 压缩</label>
        </div>
        <small id="photoMsg" role="status">可拖入本机图片。裁切仅改变显示区域。</small>
        <div id="photoAxes"></div>
        <div class="ctrl"><label>来源类型</label><select id="photoType">
          <option value="unknown">来源待核</option><option value="ai">AI 概念图</option>
          <option value="real">实拍</option><option value="product">产品截图</option>
          <option value="illustration">插画</option></select></div>
        <div class="ctrl"><label>公开署名</label><input class="in" id="photoCredit" maxlength="80"></div>
        <div class="ctrl"><label>图片说明</label><input class="in" id="photoAlt" maxlength="160"></div>
        <div class="ctrl"><label>图注</label><input class="in" id="photoCaption" maxlength="120"></div>
      </details>
"""
PHOTO_EDITOR = r"""
  const axes={x:['水平焦点',0,100,1],y:['垂直焦点',0,100,1],zoom:['缩放',1,4,.05],
              opacity:['不透明度',0,100,1],mask:['渐变遮罩',0,100,1]};
  const picturePanel=$('#photosPanel'), photoMsg=$('#photoMsg');
  const replacedPhotos=new WeakSet();
  let photo=null, preview=null;
  function photoState(fig) {
    const img=fig.querySelector('img'), style=fig.style;
    const n=k=>parseFloat(style.getPropertyValue('--'+k));
    return {src:img.getAttribute('src')||'',alt:img.alt,origin:fig.dataset.origin,
      credit:fig.querySelector('.ph-attrib').dataset.credit || '',
      caption:fig.querySelector('.ph-caption').textContent,
      x:n('x'),y:n('y'),zoom:n('magnify'),opacity:Math.round(n('alpha')*100),mask:Math.round(n('mask')*100)};
  }
  function paintPhoto(fig,state) {
    const img=fig.querySelector('img');
    if (state.src) {
      if (img.getAttribute('src')!==state.src) img.setAttribute('src',state.src);
    } else img.removeAttribute('src');
    img.hidden=!state.src;
    fig.querySelector('.ph-missing').hidden=Boolean(state.src);
    img.alt=state.alt;
    fig.dataset.origin=state.origin;
    const cap=fig.querySelector('.ph-caption'),attr=fig.querySelector('.ph-attrib');
    if (cap.textContent!==state.caption) cap.textContent=state.caption;
    const label=Array.from($('#photoType').options).find(o=>o.value===state.origin)?.textContent;
    attr.dataset.credit=state.credit;
    attr.textContent=(state.caption?' · ':'')+(state.src?label:'待补图')+(state.credit?' / '+state.credit:'');
    for (const [k,v] of Object.entries({x:state.x+'%',y:state.y+'%',magnify:state.zoom,
                                      alpha:state.opacity/100,mask:state.mask/100}))
      fig.style.setProperty('--'+k,String(v));
  }
  function changePhoto(fig,patch) {
    if (!fig) return;
    const before=photoState(peers.get(fig)),after={...before,...patch};
    const changed=replacedPhotos.has(fig);
    const run=fwd=>[fig,peers.get(fig)].forEach(n=>{
      if (changed || (fwd && before.src!==after.src)) replacedPhotos.add(n);
      else replacedPhotos.delete(n);
      paintPhoto(n,fwd?after:before);
    });
    if (Object.keys(patch).every(k=>before[k]===after[k])) {run(false);return;}
    run(true); pushRecord({run});
  }
  function selectPhoto(fig) {
    finish(); photo=fig; picturePanel.open=true;
    syncPhotoControls();
  }
  function insertSide(sl) {
    finish();
    const gallery=document.createElement('div');
    gallery.className='ph-gallery';
    gallery.innerHTML='<figure style="--x:50%;--y:50%;--magnify:1;--alpha:1;--mask:0" data-photo-slot="0" data-origin="unknown">'+
      '<img data-hs-photo="'+sl.dataset.index+'-0" hidden alt=""><span class="ph-missing">待补图片</span>'+
      '<figcaption><span class="ph-caption"></span><span class="ph-attrib">待补图</span></figcaption></figure>';
    const copy=gallery.cloneNode(true);
    bindTree(gallery,copy);
    const run=fwd=>{
      for(const [host,node] of [[sl,gallery],[peers.get(sl),copy]]) {
        host.classList.toggle('ph-side',fwd);
        if (fwd) host.append(node); else node.remove();
      }
    };
    run(true);pushRecord({run});selectPhoto(gallery.firstElementChild);
    return gallery.firstElementChild;
  }
  $('#addSide').onclick=()=>{insertSide(activeSlide());$('#photoFile').click();};
  $('#removeSide').onclick=()=>{
    finish();
    const sl=activeSlide(), gallery=sl.querySelector('.ph-gallery');
    if(!sl.classList.contains('ph-side') || !gallery) return;
    const run=fwd=>{
      for(const [host,node] of [[sl,gallery],[peers.get(sl),peers.get(gallery)]]) {
        host.classList.toggle('ph-side',!fwd);
        if (fwd) node.remove(); else host.append(node);
      }
    };
    run(true);pushRecord({run});
  };
  function exportInset(sl,obj,key,restore) {
    if (!sl.classList.contains('ph-side')) {delete obj[key];return;}
    const fig=sl.querySelector('.ph-gallery figure'), state=photoState(fig);
    if (!restore && state.src) state.src='__HS_PHOTO_'+sl.dataset.index+'-0__';
    obj[key]=replacedPhotos.has(fig)?state:{...obj[key],...state};
  }
  function syncPhotoControls() {
    const sl=activeSlide();
    $('#sideTools').hidden=!sl || sl.classList.contains('ph') ||
        !['content','dark','cover','closing'].includes(sl.dataset.layout);
    $('#addSide').hidden=!!sl?.classList.contains('ph-side');
    $('#removeSide').hidden=!$('#addSide').hidden;
    const list=Array.from(activeSlide()?.querySelectorAll('.ph-gallery figure')||[]);
    picturePanel.hidden=!list.length;
    if (!list.includes(photo)) photo=list[0]||null;
    if (!photo) return;
    const s=photoState(photo);
    const slots=$('#photoSlots');
    slots.replaceChildren();
    list.forEach((fig,i)=>{
      const b=document.createElement('button'); b.className='mini';
      b.textContent='图片 '+(i+1); b.setAttribute('aria-pressed',String(fig===photo));
      b.onclick=()=>selectPhoto(fig); slots.append(b);
    });
    for (const k of Object.keys(axes)) {
      $('#ph-'+k).value=s[k]; $('#ph-'+k+'-out').textContent=s[k]+(k==='zoom'?'×':'%');
    }
    for (const [id,key] of Object.entries({Type:'origin',Credit:'credit',Alt:'alt',Caption:'caption'})) {
      const input=$('#photo'+id);
      if (root.activeElement!==input) input.value=s[key];
      input.onchange=()=>changePhoto(photo,{[key]:input.value.trim()});
    }
  }
  for (const [key,[label,min,max,step]] of Object.entries(axes)) {
    const row=document.createElement('div'); row.className='ctrl';
    row.innerHTML='<label for="ph-'+key+'">'+label+'</label><input type="range" id="ph-'+key+'"><small id="ph-'+key+'-out"></small>';
    const input=row.querySelector('input');
    Object.assign(input,{min,max,step});
    input.oninput=()=>{
      if (!photo) return;
      preview=photo;
      paintPhoto(photo,{...photoState(photo),[key]:Number(input.value)});
      row.querySelector('small').textContent=input.value+(key==='zoom'?'×':'%');
    };
    input.onchange=()=>{
      changePhoto(preview||photo,{[key]:Number(input.value)});
      preview=null;
    };
    $('#photoAxes').append(row);
  }
  $('#photoReset').onclick=()=>changePhoto(photo,{x:50,y:50,zoom:1});
  async function replacePhoto(fig,file) {
    if (!fig || !file) return;
    const compress=$('#reducePhoto').checked;
    try {
      if (!/^image\/(png|webp|jpeg|avif)$/.test(file.type) || file.size>32*1024*1024)
        throw Error('请选择 32MB 以内的 PNG、JPEG、WebP 或 AVIF');
      const uri=await new Promise((resolve,reject)=>{
        const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=reject;r.readAsDataURL(file);
      });
      const img=new Image();img.src=uri;await img.decode();
      if (!img.naturalWidth || img.naturalWidth*img.naturalHeight>64000000) throw Error('图片分辨率过大，请先缩小');
      let src=uri;
      if (compress) {
        const canvas=document.createElement('canvas');
        const scale=Math.min(1,2400/Math.max(img.naturalWidth,img.naturalHeight));
        canvas.width=Math.max(1,Math.round(img.naturalWidth*scale));
        canvas.height=Math.max(1,Math.round(img.naturalHeight*scale));
        canvas.getContext('2d').drawImage(img,0,0,canvas.width,canvas.height);
        const reduced=canvas.toDataURL('image/webp',.88);
        if (reduced.startsWith('data:image/') && reduced.length<src.length) src=reduced;
      }
      changePhoto(fig,{src,x:50,y:50,zoom:1,credit:'',origin:'unknown',alt:'',caption:''});
      photoMsg.textContent='已更换 · '+Math.round(src.length*.75/1024)+' KB，请核实来源与图注';
    } catch(err) {photoMsg.textContent=err.message || '图片读取失败，原图已保留';}
  }
  $('#replacePhoto').onclick=()=>$('#photoFile').click();
  $('#photoFile').onchange=e=>{replacePhoto(photo,e.target.files[0]);e.target.value='';};
  for (const kind of ['dragover','drop']) window.addEventListener(kind,e=>{
    if (panel.hidden || !e.dataTransfer?.types.includes('Files')) return;
    e.preventDefault();
    let fig=e.target.closest?.('.ph-gallery figure') || (e.target===host?photo:null);
    if (kind==='drop' && !photo && !$('#sideTools').hidden) fig=insertSide(activeSlide());
    if (kind==='drop' && fig) {
      selectPhoto(fig); replacePhoto(fig,e.dataTransfer.files[0]);
    }
  },true);
  function exportPhotos(sl,obj,restore) {
    const read=(obj,key,sel)=>{
      const txt=readEl(sl,sel,obj[key]);if(txt!==undefined && (txt || key in obj)) obj[key]=txt;
    };
    read(obj,'title','.ph-title');read(obj,'eyebrow','.ph-eye');
    read(obj,'lead' in obj?'lead':('subtitle' in obj?'subtitle':'claim'),'.ph-lead');
    read(obj,'source' in obj?'source':'foot_point','.ph-meta');
    if(obj.metric) for (const k of ['value','label','unit']) read(obj.metric,k,'.ph-'+k);
    sl.querySelectorAll('.ph-bullets li').forEach((el,i)=>{if(el.dataset.hsEdited) obj.bullets[i]=el.textContent;});
    obj.photos=Array.from(sl.querySelectorAll('.ph-gallery figure'),(fig,i)=>{
      const old=obj.photos?.[i]||{}, item=photoState(fig);
      if (!restore && item.src) item.src='__HS_PHOTO_'+fig.querySelector('img').dataset.hsPhoto+'__';
      if (replacedPhotos.has(fig)) return item;
      if (isBound(old.caption) && !fig.querySelector('.ph-caption').dataset.hsEdited &&
          item.caption===expandLedger(old.caption,new Map(ledgerMeta.map(e=>[e.id,e])))) item.caption=old.caption;
      return {...old,...item};
    });
  }
"""
