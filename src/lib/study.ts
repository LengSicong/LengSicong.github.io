import { setupFlight } from "./flight";
import { setupTurntable } from "./turntable";

export function setupStudy(root: HTMLElement) {
  const reset = setupTurntable(root);
  const controls = root.querySelector<HTMLElement>(".study-controls")!;
  const buttons = controls.querySelectorAll<HTMLButtonElement>("[data-view]");
  const model = root.querySelector<HTMLElement>(".turntable")!;
  const ink = root.querySelector("template")!.content.querySelector("img")!;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const view = new URLSearchParams(location.search).get("view");

  const dialog = document.querySelector<HTMLDialogElement>("#grasp-comparison")!;
  const flight = setupFlight(root, dialog, reduced);
  function show(mode: string, animate = true) {
    if (mode === "ink" && !ink.isConnected) root.prepend(ink);
    reset();
    root.dataset.mode = mode;
    ink.hidden = mode !== "ink";
    model.hidden = mode !== "model";
    flight.show(mode === "motion", animate);
    buttons.forEach(btn => btn.setAttribute("aria-pressed", String(mode === btn.dataset.view)));
    if (animate && !reduced.matches) {
      (mode === "motion" ? flight.el : mode === "model" ? model : ink).animate([{opacity:0}, {opacity:1}], {duration:220});
    }
  }
  buttons.forEach(btn => btn.addEventListener("click", () => show(btn.dataset.view!)));
  flight.el.addEventListener("error", () => {
    controls.querySelector<HTMLButtonElement>('[data-view="motion"]')!.hidden = true;
    if (root.dataset.mode === "motion") show("model", false);
  });
  show(view === "ink" || view === "model" ? view : "motion", false);

  const trigger = root.querySelector<HTMLButtonElement>(".compare")!;
  const video = dialog.querySelector("video")!;
  const canvas = dialog.querySelector("canvas")!;
  const ctx = canvas.getContext("2d");
  controls.hidden = false;
  if (!ctx || !dialog.showModal) {
    trigger.addEventListener("click", () => location.assign(video.src));
    flight.el.addEventListener("click", () => {
      if (root.dataset.scene === "pair" || root.dataset.scene === "wipe") trigger.click();
    });
    return;
  }

  const layouts = dialog.querySelectorAll<HTMLButtonElement>("[data-layout]");
  const timeline = dialog.querySelector<HTMLInputElement>(".time-track input")!;
  const split = dialog.querySelector<HTMLInputElement>(".split input")!;
  const trace = dialog.querySelector<HTMLButtonElement>(".trace")!;
  const moments = dialog.querySelectorAll<HTMLButtonElement>("[data-frame]");
  const points: number[][] = JSON.parse(canvas.dataset.track!);
  const toggle = dialog.querySelector<HTMLButtonElement>(".run")!;
  const speed = dialog.querySelector<HTMLButtonElement>(".speed")!;
  const time = dialog.querySelector("output")!;
  const visual = dialog.querySelector<HTMLElement>(".visual")!;
  const width = 852, height = 1104, fps = 50, last = +timeline.max;
  let wipe = false, loop = 0, previous = -1;
  let mode = "auto", sweeping = false, transitioning = false, resume = false;
  let offset = width, divider = .5, customTrace = false;
  const rates = [.5, 1, .25];
  let rate = 0;

  // Each half moves towards the other at its original aspect ratio.
  // The clip window narrows as their origins converge.
  function position(distance: number) {
    offset = Math.round(width * distance);
    const span = width + offset;
    const buffer = offset ? width * 2 : width;
    if (canvas.width !== buffer) canvas.width = buffer;
    canvas.style.width = (100 * buffer / span) + "%";
    visual.style.setProperty("--panels", String(span / width));
  }

  // Both views are encoded in a single frame, so scrubbing or buffering
  // cannot drift one camera relative to the other.
  function draw() {
    if (!ctx || video.readyState < 2 || !dialog.open) return;
    const span = width + offset;
    const column = offset + Math.round((width-offset) * divider);
    visual.style.setProperty("--share", String(column / span));
    if (offset === width) {
      ctx.drawImage(video,0,0);
    } else {
      if (column) ctx.drawImage(video,0,0,column,height,0,0,column,height);
      if (column < span) ctx.drawImage(video,width+column-offset,0,span-column,height,column,0,span-column,height);
    }
    if (trace.getAttribute("aria-pressed") !== "true") return;
    // Manual cork centres in the original 1080 × 1400 crop. The real
    // frames are held for two output frames, the 3D view has subframes.
    const frame = Math.min(last, Math.floor(video.currentTime * fps + .0001));
    const index = Math.floor(frame/2);
    for (const x0 of offset ? [0,offset] : [0]) {
      ctx.save();
      if (offset) {
        ctx.beginPath();
        ctx.rect(x0 ? column : 0,0,x0 ? span-column : column,height);
        ctx.clip();
      }
      ctx.translate(x0,0);
      ctx.scale(width/1080,height/1400);
      ctx.lineCap = "round";
      ctx.beginPath();
      for (const [x,y] of points.slice(0,index+1)) ctx.lineTo(x,y);
      ctx.strokeStyle = "rgba(23,39,19,.36)";
      ctx.lineWidth = 8;
      ctx.stroke();
      ctx.setLineDash([2,16]);
      ctx.strokeStyle = "#fffcdb";
      ctx.lineWidth = 6;
      ctx.stroke();
      const [x,y] = points[index];
      ctx.setLineDash([]);
      ctx.beginPath();
      ctx.arc(x,y,46,0,Math.PI*2);
      ctx.strokeStyle = "rgba(35,48,23,.65)";
      ctx.lineWidth = 9;
      ctx.stroke();
      ctx.strokeStyle = "#fffcdb";
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.restore();
    }
  }

  function refresh() {
    const frame = Math.min(last, Math.floor(video.currentTime * fps + .0001));
    // The two taps share one clock. Switch on a natural loop, never a seek.
    if (mode === "auto" && !video.paused && previous - frame > last / 2) {
      wipe = !wipe;
      transitioning = true;
      dialog.dataset.format = wipe ? "wipe" : "pair";
    }
    if (transitioning) {
      const t = Math.min(1, video.currentTime / .2);
      const eased = t*t*(3-2*t);
      position(wipe ? 1-eased : eased);
      transitioning = t < 1;
    }
    if (sweeping && (wipe || transitioning)) {
      divider = .5 + .36 * Math.cos(2 * Math.PI * video.currentTime * fps / (last+1));
      split.value = String(100 * divider);
    }
    timeline.value = String(frame);
    time.value = (frame / fps).toFixed(2) + " s";
    if (!customTrace && mode === "auto") {
      const showTrace = !wipe && frame >= 30 && frame <= 84;
      if (trace.getAttribute("aria-pressed") !== String(showTrace)) {
        trace.setAttribute("aria-pressed", String(showTrace));
      }
    }
    if (frame !== previous || video.paused || transitioning || (wipe && sweeping)) draw();
    for (const moment of moments) {
      const selected = video.paused && frame === Number(moment.dataset.frame);
      if (moment.getAttribute("aria-pressed") !== String(selected))
        moment.setAttribute("aria-pressed", String(selected));
    }
    previous = frame;
  }

  function tick() {
    refresh();
    if (dialog.open && !video.paused) loop = requestAnimationFrame(tick);
  }

  function setLayout(layout: string, animate = !reduced.matches, startWithWipe = false) {
    mode = layout;
    if (!customTrace) trace.setAttribute("aria-pressed","false");
    wipe = mode === "wipe" || startWithWipe;
    sweeping = animate;
    transitioning = false;
    dialog.dataset.format = wipe ? "wipe" : "pair";
    layouts.forEach(btn => btn.setAttribute("aria-pressed", String(btn.dataset.layout === mode)));
    position(wipe ? 0 : 1);
    previous = -1;
    refresh();
  }

  function seek(frame: number) {
    video.pause();
    // Seek inside the requested frame, avoiding keyframe-boundary rounding.
    video.currentTime = (frame+.15)/fps;
    refresh();
  }

  function play() {
    if (document.hidden || !dialog.open) return;
    video.playbackRate = rates[rate];
    video.play().catch(() => {
      if (dialog.open && video.readyState < 2) video.load();
    });
  }

  function open(fromReel = false) {
    if (dialog.open) return;
    const initialWipe = fromReel && root.dataset.scene === "wipe";
    const reelFrame = Math.floor(flight.el.currentTime * 48);
    const progress = initialWipe ? (reelFrame - 312)/188 : (reelFrame - 168)/144;
    const frame = fromReel ? Math.max(0,Math.min(last,Math.floor(98 * progress))) : 0;
    document.querySelectorAll<HTMLVideoElement>(".film video").forEach(film => film.pause());
    split.value = "50";
    divider = .5;
    dialog.showModal();
    flight.sync();
    if (!video.readyState) video.load();
    video.currentTime = (frame + .15)/fps;
    setLayout(reduced.matches ? (initialWipe ? "wipe" : "pair") : "auto", !reduced.matches, initialWipe);
    if (reduced.matches) seek(fromReel ? frame : 30);
    else if (document.hidden) resume = true;
    else play();
  }

  trigger.addEventListener("click", () => open());
  flight.el.addEventListener("click", () => {
    if (root.dataset.scene === "pair" || root.dataset.scene === "wipe") open(true);
  });
  dialog.querySelector(".dismiss")!.addEventListener("click", () => dialog.close());
  layouts.forEach(btn => btn.addEventListener("click", () => {
    const auto = btn.dataset.layout === "auto";
    setLayout(btn.dataset.layout!, auto || !reduced.matches);
    if (auto || (btn.dataset.layout === "wipe" && !reduced.matches)) play();
  }));
  split.addEventListener("pointerdown", () => setLayout("wipe", false));
  split.addEventListener("input", () => {
    if (mode !== "wipe" || sweeping) setLayout("wipe", false);
    divider = Number(split.value) / 100;
    draw();
  });
  timeline.addEventListener("input", () => seek(+timeline.value));
  trace.addEventListener("click", () => {
    customTrace = true;
    trace.setAttribute("aria-pressed", String(trace.getAttribute("aria-pressed") !== "true"));
    draw();
  });
  for (const moment of moments) moment.addEventListener("click", () => {
    seek(Number(moment.dataset.frame));
  });
  speed.addEventListener("click", () => {
    rate = (rate+1) % rates.length;
    video.playbackRate = rates[rate];
    speed.textContent = rates[rate] + "×";
  });
  const togglePlay = () => video.paused ? play() : video.pause();
  toggle.addEventListener("click", togglePlay);
  canvas.addEventListener("click", togglePlay);
  video.addEventListener("play", () => {
    dialog.toggleAttribute("data-running",true);
    toggle.setAttribute("aria-label","Pause");
    previous = -1;
    cancelAnimationFrame(loop);
    tick();
  });
  video.addEventListener("pause", () => {
    cancelAnimationFrame(loop);
    dialog.toggleAttribute("data-running",false);
    toggle.setAttribute("aria-label","Play");
    refresh();
  });
  for (const name of ["seeked","loadeddata","playing"]) video.addEventListener(name,draw);
  video.addEventListener("error", () => {
    if (dialog.open) dialog.querySelector("#grasp-note")!.textContent = "The recording could not load. Please reload the page and try again.";
  });
  dialog.addEventListener("keydown", event => {
    if ((event.key === "ArrowRight" || event.key === "ArrowLeft") && !(event.target instanceof HTMLInputElement)) {
      event.preventDefault();
      seek(Math.max(0, Math.min(last, Number(timeline.value) + (event.key === "ArrowRight" ? 1 : -1))));
    }
    if (event.key === "Escape") {
      event.preventDefault();
      dialog.close();
    }
  });
  dialog.addEventListener("close", () => { resume = false; video.pause(); cancelAnimationFrame(loop); });
  dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
  document.addEventListener("visibilitychange", () => {
    if (!dialog.open) return;
    if (document.hidden) {
      resume = !video.paused;
      video.pause();
    } else if (resume) {
      resume = false;
      play();
    }
  });
  reduced.addEventListener("change", () => {
    if (!dialog.open || !reduced.matches) return;
    resume = false;
    video.pause();
    setLayout(wipe ? "wipe" : "pair", false);
  });
  if (view === "compare" || view === "story") open();
}
