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

// Is it a scan? A page without text, or with a stamp or a page number over a picture. A last page with nothing but 'Page 3 of 3' is not:
// it has no picture, next to no drawn lines (letters can be drawn as shapes), and every letter that it prints is in the text we read.
export async function isScan(page, words) {
  const n = textChars(words);
  if (n >= 40) return false;
  if (!n || !page.getOperatorList) return true;
  const { fnArray, argsArray } = await page.getOperatorList();
  let drawn = 0, letters = 0;
  fnArray.forEach((fn, i) => {
    if (fn >= 82 && fn <= 90 || fn === 62) drawn += 100;
    else if (fn === 91) drawn++;
    else if (fn >= 44 && fn <= 47) letters += (argsArray[i] || []).flat().filter((g) => g && typeof g === 'object' && !g.isSpace && g.unicode !== ' ').length;
  });
  return drawn > 12 || letters > n;
}

// Where pictures stand on a page: [x0, y0, x1, y1] in the same points. Rows can hide inside them, and no text shows it.
// 82 to 92 are pdf.js's painting codes for pictures; a part's own drawing list carries its own place.
export async function pagePictures(page) {
  if (!page.getOperatorList) return [];
  const vp = page.getViewport({ scale: 1 }), { fnArray, argsArray } = await page.getOperatorList(), out = [];
  const mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
  let m = [1, 0, 0, 1, 0, 0];
  const kept = [];
  fnArray.forEach((fn, i) => {
    const a = argsArray[i];
    if (fn === 10) kept.push(m); // save
    else if (fn === 11) m = kept.pop() || m; // restore
    else if (fn === 12) m = mul(m, a); // transform
    else if (fn === 74) { kept.push(m); if (a && a[0]) m = mul(m, a[0]); } // a form begins
    else if (fn === 75) m = kept.pop() || m;
    else if (fn >= 82 && fn <= 90) {
      const at = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([x, y]) => vp.convertToViewportPoint(m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]));
      const xs = at.map((q) => q[0]), ys = at.map((q) => q[1]);
      out.push([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]);
    }
  });
  return out;
}
