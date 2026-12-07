/* Gentle music-box Christmas chime synthesized via Web Audio API (no external mp3 required) */
window.DessertAudio = (() => {
  let ctx = null;
  let muted = false;

  const MELODY = [
    [659.25, 0.00, 0.22], // E5
    [659.25, 0.22, 0.22], // E5
    [659.25, 0.44, 0.40], // E5
    [659.25, 0.88, 0.22], // E5
    [659.25, 1.10, 0.22], // E5
    [659.25, 1.32, 0.40], // E5
    [659.25, 1.76, 0.22], // E5
    [783.99, 1.98, 0.22], // G5
    [523.25, 2.20, 0.28], // C5
    [587.33, 2.48, 0.18], // D5
    [659.25, 2.66, 0.65], // E5
  ];

  function ensureContext() {
    if (!ctx && (window.AudioContext || window.webkitAudioContext)) {
      const Ctor = window.AudioContext || window.webkitAudioContext;
      ctx = new Ctor();
    }
    if (ctx && ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }
  }

  function playNote(freq, startTime, duration, volume = 0.09) {
    if (!ctx) return;
    const osc = ctx.createOscillator();
    const bellOver = ctx.createOscillator();
    const gain = ctx.createGain();

    osc.type = "triangle";
    osc.frequency.setValueAtTime(freq, startTime);

    bellOver.type = "sine";
    bellOver.frequency.setValueAtTime(freq * 2, startTime);

    const overGain = ctx.createGain();
    overGain.gain.setValueAtTime(0.22, startTime);

    gain.gain.setValueAtTime(0.0001, startTime);
    gain.gain.exponentialRampToValueAtTime(volume, startTime + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.0001, startTime + duration + 0.18);

    osc.connect(gain);
    bellOver.connect(overGain);
    overGain.connect(gain);
    gain.connect(ctx.destination);

    osc.start(startTime);
    bellOver.start(startTime);
    osc.stop(startTime + duration + 0.22);
    bellOver.stop(startTime + duration + 0.22);
  }

  function playWelcomeChime() {
    if (muted) return;
    try {
      ensureContext();
      if (!ctx) return;
      const base = ctx.currentTime + 0.04;
      MELODY.forEach(([freq, offset, dur]) => playNote(freq, base + offset, dur, 0.08));
      // Warm final triad
      playNote(261.63, base + 2.66, 0.8, 0.045);
      playNote(392.00, base + 2.66, 0.8, 0.04);
    } catch (_) {
      // Ignore audio errors cleanly
    }
  }

  function playClickSparkle() {
    if (muted || !ctx) return;
    try {
      const now = ctx.currentTime;
      playNote(783.99, now, 0.09, 0.035);
    } catch (_) {
      // Ignore
    }
  }

  function toggleMute() {
    muted = !muted;
    return muted;
  }

  function isMuted() {
    return muted;
  }

  return { playWelcomeChime, playClickSparkle, toggleMute, isMuted };
})();
