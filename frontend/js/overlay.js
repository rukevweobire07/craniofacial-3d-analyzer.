// Drawing the photo with its landmarks. Used by the Face Analyzer and the
// Landmark Studio so both pages draw things the same way.

export const DEFAULT_OPTIONS = {
  showPhoto: true,
  showMesh: false,      // all 478 mesh points
  showPoints: true,     // the landmarks used by measurements
  showLabels: true,     // index numbers beside those landmarks
  showLines: true,      // lines that show each measurement
  groups: { vertical: true, eyes: true, nose: true },
  highlight: '',        // a measurement id, or '' for all
};

function activeLandmarks(defs, highlight) {
  if (!highlight) return null;
  const measurement = defs.measurements.find((m) => m.id === highlight);
  return measurement ? new Set(measurement.landmarks) : null;
}

export function drawScene(canvas, img, analysis, defs, options) {
  const opts = { ...DEFAULT_OPTIONS, ...options };
  const ctx = canvas.getContext('2d');
  canvas.width = img.naturalWidth;
  canvas.height = img.naturalHeight;

  if (opts.showPhoto) ctx.drawImage(img, 0, 0);
  else {
    ctx.fillStyle = '#05080f';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }
  if (!analysis) return;

  const unit = canvas.width / 260;            // everything scales with the photo
  const radius = Math.max(2.5, unit);
  const byName = Object.fromEntries(analysis.points.map((p) => [p.name, p]));
  const active = activeLandmarks(defs, opts.highlight);
  const groupColor = (group) => defs.groups[group].color;
  const visible = (point) => opts.groups[point.group] !== false;

  if (opts.showMesh) {
    ctx.fillStyle = 'rgba(122, 167, 255, 0.6)';
    for (const [x, y] of analysis.all_landmarks) {
      ctx.beginPath();
      ctx.arc(x, y, Math.max(1, canvas.width / 700), 0, Math.PI * 2);
      ctx.fill();
    }
  }

  if (opts.showLines) {
    for (const m of defs.measurements) {
      const dimmed = opts.highlight && m.id !== opts.highlight;
      for (const [a, b] of m.lines) {
        const p = byName[a];
        const q = byName[b];
        if (!p || !q || !visible(p) || !visible(q)) continue;
        ctx.globalAlpha = dimmed ? 0.25 : 0.95;
        ctx.strokeStyle = '#4f8cff';
        ctx.lineWidth = Math.max(1.5, canvas.width / (opts.highlight === m.id ? 380 : 600));
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(q.x, q.y);
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }

  if (opts.showPoints) {
    ctx.font = `600 ${Math.round(radius * 4.4)}px system-ui, sans-serif`;
    ctx.textBaseline = 'middle';
    for (const p of analysis.points) {
      if (!visible(p)) continue;
      ctx.globalAlpha = active && !active.has(p.name) ? 0.3 : 1;
      ctx.beginPath();
      ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = groupColor(p.group);
      ctx.fill();
      ctx.lineWidth = Math.max(1, radius / 3);
      ctx.strokeStyle = '#ffffff';
      ctx.stroke();

      if (opts.showLabels) {
        const text = String(p.index);
        ctx.lineWidth = Math.max(2.5, radius / 1.3);
        ctx.strokeStyle = 'rgba(0, 0, 0, 0.8)';
        ctx.strokeText(text, p.x + radius * 1.7, p.y);
        ctx.fillStyle = '#ffffff';
        ctx.fillText(text, p.x + radius * 1.7, p.y);
      }
    }
    ctx.globalAlpha = 1;
  }
}

// The landmark closest to the pointer, or null. Used for hover tooltips.
export function findNearest(canvas, event, analysis, defs, options) {
  const opts = { ...DEFAULT_OPTIONS, ...options };
  const rect = canvas.getBoundingClientRect();
  if (!rect.width) return null;

  const scale = canvas.width / rect.width;
  const px = (event.clientX - rect.left) * scale;
  const py = (event.clientY - rect.top) * scale;
  const reach = Math.max(8, canvas.width / 90);

  const info = Object.fromEntries(defs.landmarks.map((l) => [l.index, l]));
  const candidates = [];

  if (opts.showMesh) {
    analysis.all_landmarks.forEach(([x, y], index) => candidates.push({ index, x, y }));
  }
  if (opts.showPoints) {
    for (const p of analysis.points) {
      if (opts.groups[p.group] !== false) candidates.push({ index: p.index, x: p.x, y: p.y });
    }
  }

  let best = null;
  let bestDistance = reach;
  for (const c of candidates) {
    const distance = Math.hypot(c.x - px, c.y - py);
    if (distance <= bestDistance) {
      best = c;
      bestDistance = distance;
    }
  }
  return best ? { ...best, label: info[best.index] ? info[best.index].label : null } : null;
}
