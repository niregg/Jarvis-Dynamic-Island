/**
 * HiDPI Canvas sparkline renderer for live CPU and Network telemetry.
 */
function drawSparkline(canvas, values, strokeColor, maxVal = null) {
  if (!canvas || !Array.isArray(values) || values.length < 2) return;
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 240;
  const cssH = canvas.clientHeight || 36;
  const targetW = Math.round(cssW * dpr);
  const targetH = Math.round(cssH * dpr);

  if (canvas.width !== targetW || canvas.height !== targetH) {
    canvas.width = targetW;
    canvas.height = targetH;
  }

  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const peak = maxVal !== null ? maxVal : Math.max(10, ...values) * 1.15;
  const stepX = cssW / (values.length - 1);
  const padY = 4;
  const usableH = cssH - padY * 2;

  const points = values.map((v, i) => ({
    x: i * stepX,
    y: padY + usableH - (Math.max(0, Math.min(peak, v)) / peak) * usableH,
  }));

  const grad = ctx.createLinearGradient(0, 0, 0, cssH);
  grad.addColorStop(0, strokeColor + '55');
  grad.addColorStop(1, strokeColor + '05');

  ctx.beginPath();
  ctx.moveTo(points[0].x, cssH);
  for (const pt of points) {
    ctx.lineTo(pt.x, pt.y);
  }
  ctx.lineTo(points[points.length - 1].x, cssH);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);
  for (let i = 1; i < points.length; i++) {
    ctx.lineTo(points[i].x, points[i].y);
  }
  ctx.strokeStyle = strokeColor;
  ctx.lineWidth = 1.75;
  ctx.lineJoin = 'round';
  ctx.stroke();

  const last = points[points.length - 1];
  ctx.beginPath();
  ctx.arc(last.x, last.y, 2.5, 0, Math.PI * 2);
  ctx.fillStyle = strokeColor;
  ctx.fill();
}

window.drawSparkline = drawSparkline;
