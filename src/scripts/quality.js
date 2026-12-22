// Start sharp, step the picture size down if this phone or laptop cannot keep up. Never steps back up, so it does not flicker.
export function quality(gl, start, apply) {
  let ratio = start, sum = 0, n = 0, skip = 20;
  return (ms) => {
    if (skip-- > 0 || ms > 250) return;            // first frames and tab switches do not count
    sum += ms; if (++n < 45) return;
    if (sum / n > 21 && ratio > 0.75) { ratio = Math.max(0.75, ratio * 0.8); gl.setPixelRatio(ratio); apply(); skip = 10; }
    sum = n = 0;
  };
}
