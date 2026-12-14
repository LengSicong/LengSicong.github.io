// Keep the playback state independent of the viewer's choice to pause.
export function setupFlight(root: HTMLElement, dialog: HTMLDialogElement, reduced: MediaQueryList) {
  const video = root.querySelector<HTMLVideoElement>(".flight")!;
  const toggle = root.querySelector<HTMLButtonElement>(".flight-toggle")!;
  const track = root.querySelector<HTMLInputElement>(".flight-time")!;
  const films = [...document.querySelectorAll<HTMLVideoElement>(".film video")];
  const fps = 48, end = Number(track.max);
  let enabled = !reduced.matches;
  let visible = false;
  let loop = 0;

  function update(frame: number) {
    // Chapter boundaries in tools/grip/reel.mjs. Only the active
    // comparison opens the matched, full-size film on a direct click.
    const scene = frame < 57 ? "ink" : frame < 157 ? "orbit" :
      frame < 312 ? "pair" : frame < 505 ? "wipe" : frame < 790 ? "catch" : "ink";
    if (scene !== root.dataset.scene) root.dataset.scene = scene;
    track.value = String(frame);
    track.style.setProperty("--done", (100 * frame / end) + "%");
  }
  function tick() {
    if (video.paused) return;
    update(Math.min(end, Math.floor(video.currentTime * fps)));
    loop = requestAnimationFrame(tick);
  }
  function sync() {
    if (!enabled || !visible || video.hidden || document.hidden || dialog.open ||
      films.some(film => !film.paused)) {
      video.pause();
    } else if (video.paused) {
      video.play().catch(() => { /* The visible play button also works with autoplay blocked. */ });
    }
  }
  function togglePlayback() {
    enabled = video.paused;
    if (enabled) films.forEach(film => film.pause());
    sync();
  }
  toggle.addEventListener("click", togglePlayback);
  video.addEventListener("click", () => {
    if (root.dataset.scene !== "pair" && root.dataset.scene !== "wipe") togglePlayback();
  });
  video.addEventListener("play", () => {
    toggle.setAttribute("aria-label", "Pause animation");
    root.setAttribute("data-playing", "");
    cancelAnimationFrame(loop);
    tick();
  });
  video.addEventListener("pause", () => {
    cancelAnimationFrame(loop);
    root.removeAttribute("data-playing");
    toggle.setAttribute("aria-label", "Play animation");
  });
  track.addEventListener("input", () => {
    enabled = false;
    video.pause();
    const frame = Number(track.value);
    if (!video.readyState && video.networkState !== video.NETWORK_LOADING) video.load();
    video.currentTime = (frame + .15) / fps;
    update(frame);
  });
  for (const film of films) {
    film.addEventListener("play", sync);
    film.addEventListener("pause", sync);
  }
  document.addEventListener("visibilitychange", sync);
  dialog.addEventListener("close", sync);
  reduced.addEventListener("change", () => {
    if (reduced.matches) { enabled = false; sync(); }
  });
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting && entry.intersectionRatio >= .2;
    sync();
  }, { threshold: [.2] }).observe(root);
  return {
    el: video,
    show(active: boolean, manual: boolean) {
      if (active && manual) {
        enabled = true;
        films.forEach(film => film.pause());
      }
      video.hidden = !active;
      if (active) update(Math.floor(video.currentTime * fps));
      sync();
    },
    sync,
  };
}
