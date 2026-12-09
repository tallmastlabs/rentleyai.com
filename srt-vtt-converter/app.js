// SRT / VTT converter and timestamp shifter. MIT licence. Runs entirely in the browser.
const $ = (s) => document.querySelector(s);
const ev = (n) => { try { window.goatcounter?.count?.({ path: n, title: n, event: true }); } catch (e) { /* ignore */ } };
let name = 'subtitles'; let sent = false;

const EXAMPLE = `1
00:00:01,200 --> 00:00:04,000
Four score and seven years ago

2
00:00:04,300 --> 00:00:08,900
our fathers brought forth on this continent
a new nation, conceived in liberty,

3
00:00:09,100 --> 00:00:12,500
and dedicated to the proposition
that all men are created equal.
`;

function shiftMs() {
  const v = parseFloat(String($('#shift').value).replace(',', '.'));
  const sign = $('#dir').value === 'later' ? 1 : -1;
  return isFinite(v) ? sign * v * 1000 : 0;
}

function run() {
  const text = $('#in').value;
  if (!text.trim()) { $('#out').value = ''; $('#status').textContent = ''; $('#dl').disabled = true; return; }
  const p = Subs.parse(text);
  if (!p.cues.length) { $('#out').value = ''; $('#status').innerHTML = '<span class="warn">No subtitle cues found. Paste the contents of an .srt or .vtt file (lines like 00:00:01,000 --> 00:00:03,000).</span>'; $('#dl').disabled = true; return; }
  const fps = $('#fps').value.split('>');
  const factor = fps.length === 2 ? parseFloat(fps[0]) / parseFloat(fps[1]) : 1;
  const from = Math.max(1, parseInt($('#from').value, 10) || 1);
  const t = Subs.transform(p.cues, { shiftMs: shiftMs(), factor, from });
  const fmt = $('#fmt').value;
  $('#out').value = Subs.write(t.cues, fmt);
  const c = Subs.check(t.cues);
  const bits = [`Read ${p.cues.length} cues from ${p.format.toUpperCase()}`];
  if (p.skipped) bits.push(`${p.skipped} block${p.skipped > 1 ? 's' : ''} without a valid time line skipped`);
  if (shiftMs()) bits.push(`shifted ${shiftMs() > 0 ? 'later' : 'earlier'} by ${Math.abs(shiftMs()) / 1000} s${from > 1 ? ` from cue ${from}` : ''}`);
  if (factor !== 1) bits.push(`rescaled for ${fps[0]} to ${fps[1]} fps`);
  if (t.clamped) bits.push(t.clamped > 1 ? `${t.clamped} cues would start before 0:00 and were set to 0:00` : '1 cue would start before 0:00 and was set to 0:00');
  if (c.overlaps) bits.push(`${c.overlaps} cue${c.overlaps > 1 ? 's overlap' : ' overlaps'} the one before`);
  if (c.backwards) bits.push(`${c.backwards} cue${c.backwards > 1 ? 's end' : ' ends'} before ${c.backwards > 1 ? 'they start' : 'it starts'}`);
  $('#status').textContent = bits.map((b) => b[0].toUpperCase() + b.slice(1)).join('. ') + '.';
  $('#dl').disabled = false;
  if (!sent) { sent = true; ev('srt-vtt-used'); }
}

function readFile(f) {
  if (!f) return;
  name = f.name.replace(/\.(srt|vtt|txt)$/i, '') || 'subtitles';
  const r = new FileReader();
  r.onload = () => {
    $('#in').value = r.result;
    if (/\.vtt$/i.test(f.name)) $('#fmt').value = 'srt'; else if (/\.srt$/i.test(f.name)) $('#fmt').value = 'vtt';
    run();
  };
  r.readAsText(f);
}

document.addEventListener('DOMContentLoaded', () => {
  ['#in', '#shift', '#dir', '#from', '#fps', '#fmt'].forEach((s) => { $(s).addEventListener('input', run); $(s).addEventListener('change', run); });
  $('#file').addEventListener('change', (e) => readFile(e.target.files[0]));
  const d = $('#drop');
  d.addEventListener('dragover', (e) => { e.preventDefault(); d.classList.add('over'); });
  d.addEventListener('dragleave', () => d.classList.remove('over'));
  d.addEventListener('drop', (e) => { e.preventDefault(); d.classList.remove('over'); readFile(e.dataTransfer.files[0]); });
  $('#copy').addEventListener('click', () => { navigator.clipboard?.writeText($('#out').value); $('#copy').textContent = 'Copied'; setTimeout(() => { $('#copy').textContent = 'Copy result'; }, 1200); });
  $('#dl').addEventListener('click', () => {
    const fmt = $('#fmt').value;
    const type = fmt === 'vtt' ? 'text/vtt' : 'text/plain';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([$('#out').value], { type: type + ';charset=utf-8' }));
    a.download = `${name}.${fmt}`; a.click(); ev('srt-vtt-download-' + fmt);
  });
  $('#ex').addEventListener('click', () => { $('#in').value = EXAMPLE; name = 'gettysburg'; $('#fmt').value = 'vtt'; run(); });
});
