"""Browser-side sampling of image resolution, crop and contrast behind headings."""

PROBE = r"""
  function photoQuality(sl,pg,errors,warnings) {
    const photos=[];
    if (!sl.classList.contains('ph')) return photos;
    const gallery=sl.querySelector('.ph-gallery');
    const frame=sl.getBoundingClientRect(), area=gallery.getBoundingClientRect();
    if (!sl.matches('.ph-split,.ph-asymmetric') && area.width<frame.width*.86)
      errors.push({page:pg,type:'photo-width',msg:'图片区域没有铺满版式宽度'});
    const title=sl.querySelector('.ph-title');
    const heading=title.getBoundingClientRect();
    if (heading.bottom>frame.bottom || heading.top<frame.top || heading.right>frame.right || heading.left<frame.left)
      errors.push({page:pg,type:'photo-title',msg:'图片页标题超出画面'});
    sl.querySelectorAll('.ph-gallery figure').forEach((fig,i)=>{
      const img=fig.querySelector('img'), box=fig.getBoundingClientRect();
      if (!img.naturalWidth || !box.width || !box.height) return;
      const pct=k=>parseFloat(fig.style.getPropertyValue('--'+k));
      const scale=Math.max(box.width/img.naturalWidth,box.height/img.naturalHeight)*pct('magnify');
      const width=img.naturalWidth*scale,height=img.naturalHeight*scale;
      const visible=box.width*box.height/(width*height);
      const item={slot:i+1,width:img.naturalWidth,height:img.naturalHeight,visible:Math.round(visible*100),scale:+scale.toFixed(2)};
      photos.push(item);
      const flag=(type,msg)=>warnings.push({page:pg,type:'photo-'+type,msg:'图 '+(i+1)+' · '+msg});
      if (visible<.32) flag('crop','画面保留 '+item.visible+'%，请确认主体完整');
      if (scale>1.6) flag('resolution','放大 '+item.scale+' 倍，请检查清晰度');
      if (!sl.matches('.ph-immersive,.ph-ambient,.ph-metric')) return;
      // Estimate background light under actual text line rectangles (not bounding box margins).
      try {
        const canvas=document.createElement('canvas');
        canvas.width=96; canvas.height=54;
        const ctx=canvas.getContext('2d');
        ctx.scale(96/box.width,54/box.height);
        ctx.fillStyle='#122332'; ctx.fillRect(0,0,box.width,box.height);
        ctx.globalAlpha=pct('alpha');
        ctx.drawImage(img,(box.width-width)*pct('x')/100,(box.height-height)*pct('y')/100,width,height);
        const gradient=sl.matches('.ph-ambient') ?
          ctx.createRadialGradient(box.width/2,box.height/2,0,box.width/2,box.height/2,Math.hypot(box.width,box.height)/2) :
          ctx.createLinearGradient(0,0,box.width,0);
        if (sl.matches('.ph-ambient')) {
          gradient.addColorStop(0,'#03111dee');gradient.addColorStop(1,'#07172888');
        } else {
          gradient.addColorStop(0,'#050e1bf5');gradient.addColorStop(.39,'rgba(5,14,27,.7)');gradient.addColorStop(1,'rgba(5,14,27,.03)');
        }
        ctx.globalAlpha=pct('mask');ctx.fillStyle=gradient;ctx.fillRect(0,0,box.width,box.height);
        const pixels=ctx.getImageData(0,0,96,54).data;
        const light=c=>(c/=255)<=.04045?c/12.92:Math.pow((c+.055)/1.055,2.4);
        const ratios=[];
        sl.querySelectorAll('.ph-title,.ph-lead,.ph-stat,.ph-label').forEach(el=>{
          const range=document.createRange();range.selectNodeContents(el);
          for (const r of range.getClientRects()) {
            for (let y=Math.max(0,Math.floor((r.top-box.top)*54/box.height)); y<Math.min(54,(r.bottom-box.top)*54/box.height);y++)
              for (let x=Math.max(0,Math.floor((r.left-box.left)*96/box.width)); x<Math.min(96,(r.right-box.left)*96/box.width);x++) {
                const n=(y*96+x)*4;
                ratios.push(1.05/(.05+.2126*light(pixels[n])+.7152*light(pixels[n+1])+.0722*light(pixels[n+2])));
              }
          }
        });
        if (ratios.length) {
          ratios.sort((a,b)=>a-b);
          item.contrast_p10=+ratios[Math.floor(ratios.length*.1)].toFixed(2);
          if(item.contrast_p10<3) flag('contrast','图上文字背景对比度估计偏低，请增加遮罩或更换焦点');
        }
      } catch (_) {flag('unmeasured','无法采样，请人工确认文字对比度');}
    });
    return photos;
  }
"""
