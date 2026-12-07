// Turn a pdf.js page into words with boxes in PDF points (top-left origin), like PyMuPDF's page.get_text('words').
// Shared by the browser page and the Node benchmark check.
export async function pageWords(page) {
  const vp = page.getViewport({ scale: 1 });
  const tc = await page.getTextContent();
  const out = [];
  for (const it of tc.items) {
    const s = it.str;
    if (!s || !s.trim()) continue;
    const [a, b, c, d, e, f] = it.transform;
    // map through the viewport so rotated pages come out upright
    const [x, y] = vp.convertToViewportPoint(e, f);
    const fs = Math.hypot(c, d) || Math.hypot(a, b) || 8;
    const w = it.width || fs * 0.5 * s.length;
    const top = y - fs * 0.8, bot = y + fs * 0.2;
    const per = w / s.length;
    let i = 0;
    for (const m of s.matchAll(/\S+/g)) {
      const x0 = x + m.index * per;
      out.push({ x0, y0: top, x1: x0 + m[0].length * per, y1: bot, t: m[0] });
      i++;
    }
  }
  return out;
}

export function textChars(words) {
  return words.reduce((n, w) => n + w.t.length, 0);
}
