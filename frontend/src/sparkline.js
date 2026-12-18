/**
 * HiDPI Canvas sparkline renderer with smooth quadratic Bezier curves,
 * threshold reference guide, glowing live node, and interactive hover inspection.
 */
function traceSmoothCurve(ctx, points) {
  if (points.length === 0) return;
  ctx.moveTo(points[0].x, points[0].y);
  if (points.length === 2) {
    ctx.lineTo(points[1].x, points[1].y);
    return;
  }
  for (let i = 1; i < points.length - 1; i++) {
    const midX = (points[i].x + points[i + 1].x) * 0.5;
    const midY = (points[i].y + points[i + 1].y) * 0.5;
    ctx.quadraticCurveTo(points[i].x, points[i].y, midX, midY);
  }
  const last = points[points.length - 1];
  ctx.lineTo(last.x, last.y);
}

function drawSparkline(canvas, values, strokeColor, maxVal = null, hoverIndex = null) {
  if (!canvas || !Array.isArray(values) || values.length < 2) return;
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 240;
  const cssH = canvas.clientHeight || 44;
  const targetW = Math.round(cssW * dpr);
  const targetH = Math.round(cssH * dpr);

  if (canvas.width !== targetW || canvas.height !== targetH) {
    canvas.width = targetW;
    canvas.height = targetH;
  }

  canvas._sparkMeta = { values: values.slice(), strokeColor, maxVal };

  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const peak = maxVal !== null ? maxVal : Math.max(10, ...values) * 1.15;
  const padX = 3;
  const padY = 5;
  const usableW = Math.max(1, cssW - padX * 2);
  const usableH = Math.max(1, cssH - padY * 2);
  const stepX = usableW / (values.length - 1);

  const points = values.map((v, i) => ({
    x: padX + i * stepX,
    y: padY + usableH - (Math.max(0, Math.min(peak, v)) / peak) * usableH,
    val: v,
  }));

  // Reference threshold line (80% warning for bounded 0..100 metrics, 50% mid-line otherwise)
  const guideRatio = maxVal === 100 ? 0.8 : 0.5;
  const guideY = padY + usableH * (1 - guideRatio);
  ctx.save();
  ctx.beginPath();
  ctx.setLineDash([3, 3]);
  ctx.moveTo(padX, guideY);
  ctx.lineTo(cssW - padX, guideY);
  ctx.strokeStyle = maxVal === 100 ? 'rgba(245, 158, 11, 0.22)' : 'rgba(255, 255, 255, 0.08)';
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.restore();

  const grad = ctx.createLinearGradient(0, padY, 0, cssH);
  grad.addColorStop(0, strokeColor + '4a');
  grad.addColorStop(0.75, strokeColor + '12');
  grad.addColorStop(1, strokeColor + '00');

  ctx.beginPath();
  ctx.moveTo(points[0].x, cssH);
  ctx.lineTo(points[0].x, points[0].y);
  if (points.length === 2) {
    ctx.lineTo(points[1].x, points[1].y);
  } else {
    for (let i = 1; i < points.length - 1; i++) {
      const midX = (points[i].x + points[i + 1].x) * 0.5;
      const midY = (points[i].y + points[i + 1].y) * 0.5;
      ctx.quadraticCurveTo(points[i].x, points[i].y, midX, midY);
    }
    const lastPt = points[points.length - 1];
    ctx.lineTo(lastPt.x, lastPt.y);
  }
  ctx.lineTo(points[points.length - 1].x, cssH);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  ctx.beginPath();
  traceSmoothCurve(ctx, points);
  ctx.strokeStyle = strokeColor;
  ctx.lineWidth = 1.85;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.stroke();

  const last = points[points.length - 1];
  ctx.beginPath();
  ctx.arc(last.x, last.y, 4.5, 0, Math.PI * 2);
  ctx.fillStyle = strokeColor + '33';
  ctx.fill();

  ctx.beginPath();
  ctx.arc(last.x, last.y, 2.3, 0, Math.PI * 2);
  ctx.fillStyle = '#ffffff';
  ctx.fill();
  ctx.strokeStyle = strokeColor;
  ctx.lineWidth = 1.4;
  ctx.stroke();

  const idx = Number.isInteger(hoverIndex)
    ? Math.max(0, Math.min(points.length - 1, hoverIndex))
    : canvas._sparkHoverIdx;
  if (Number.isInteger(idx) && idx >= 0 && idx < points.length) {
    const hp = points[idx];
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(hp.x, padY - 2);
    ctx.lineTo(hp.x, cssH - 1);
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.25)';
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(hp.x, hp.y, 3.2, 0, Math.PI * 2);
    ctx.fillStyle = strokeColor;
    ctx.fill();
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    const fmt = canvas._sparkFmt || ((val) => String(Math.round(val)));
    const label = fmt(hp.val);
    ctx.font = '600 9.5px "Segoe UI Variable", "Segoe UI", sans-serif';
    const tw = ctx.measureText(label).width;
    const bw = tw + 10;
    const bh = 15;
    const bx = Math.max(2, Math.min(cssW - bw - 2, hp.x - bw * 0.5));
    const by = Math.max(2, hp.y - bh - 6);

    ctx.fillStyle = 'rgba(9, 13, 21, 0.92)';
    ctx.strokeStyle = strokeColor + '88';
    ctx.lineWidth = 1;
    ctx.beginPath();
    if (ctx.roundRect) {
      ctx.roundRect(bx, by, bw, bh, 4);
    } else {
      ctx.rect(bx, by, bw, bh);
    }
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#f8fafc';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, bx + bw * 0.5, by + bh * 0.5 + 0.5);
    ctx.restore();
  }
}

function attachSparklineHover(canvas, formatter) {
  if (!canvas || canvas._sparkHoverBound) return;
  canvas._sparkHoverBound = true;
  canvas._sparkFmt = formatter;
  canvas._sparkHoverIdx = null;

  canvas.addEventListener('pointermove', (e) => {
    const meta = canvas._sparkMeta;
    if (!meta || !meta.values || meta.values.length < 2) return;
    const rect = canvas.getBoundingClientRect();
    const relX = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(1, rect.width)));
    const idx = Math.round(relX * (meta.values.length - 1));
    if (idx !== canvas._sparkHoverIdx) {
      canvas._sparkHoverIdx = idx;
      drawSparkline(canvas, meta.values, meta.strokeColor, meta.maxVal, idx);
    }
  });

  canvas.addEventListener('pointerleave', () => {
    canvas._sparkHoverIdx = null;
    const meta = canvas._sparkMeta;
    if (meta && meta.values) {
      drawSparkline(canvas, meta.values, meta.strokeColor, meta.maxVal, null);
    }
  });
}

window.drawSparkline = drawSparkline;
window.attachSparklineHover = attachSparklineHover;
