// The Cycles turntable shares a single camera arc. Only the cover loads at rest.
// No WebGL, autoplay, tracking, or animation loop while the viewer is idle.
export function setupTurntable(root: HTMLElement) {
  const view = root.querySelector<HTMLElement>(".turntable")!;
  const cover = root.querySelector<HTMLImageElement>(".cover")!;
  const canvas = view.querySelector("canvas")!;
  const context = canvas.getContext("2d");
  const controls = root.querySelector<HTMLElement>(".study-controls")!;
  const rotate = controls.querySelector<HTMLButtonElement>(".rotate")!;
  const hint = rotate.querySelector("span")!;
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const rest = 14, last = 48;
  const clamp = (n: number) => Math.max(0, Math.min(last, Math.round(n)));
  const frames = new Map<number, HTMLImageElement>();
  let showing = rest, target = rest, position = rest;
  let manual = false, animation = 0;
  let drag: { id: number; x: number; y: number; start: number; moved: boolean } | undefined;

  function draw() {
    const wanted = clamp(position);
    // Progressive loading lets the first drag work on a slow connection too.
    let best = rest;
    for (const index of frames.keys()) {
      if (Math.abs(index - wanted) < Math.abs(best - wanted)) best = index;
    }
    if (!context || best === showing) return;
    if (best !== rest) {
      context.clearRect(0, 0, canvas.width, canvas.height);
      context.drawImage(frames.get(best)!, 0, 0, canvas.width, canvas.height);
    }
    showing = best;
    canvas.hidden = best === rest;
    cover.hidden = best !== rest;
    view.setAttribute("aria-valuenow", String(best));
  }

  // Request the intended angle first and fill nearby gaps in the background.
  const pending = new Set<number>();
  const failed = new Set<number>();
  function fill() {
    if (!context || root.dataset.mode !== "model" || pending.size >= 4 || failed.size >= 4) return;
    let next: number | undefined;
    // A passing cursor should not download the whole sequence.
    const radius = manual ? last : 2;
    for (let gap = 0; gap <= radius; gap++) {
      for (const i of [target + gap, target - gap]) {
        if (i >= 0 && i <= last && i !== rest && !frames.has(i) && !pending.has(i) && !failed.has(i)) {
          next = i;
          break;
        }
      }
      if (next !== undefined) break;
    }
    if (next === undefined) return;
    const i = next;
    pending.add(i);
    const image = new Image();
    image.decoding = "async";
    image.onload = () => {
      pending.delete(i);
      frames.set(i, image);
      draw();
      fill();
    };
    image.onerror = () => {
      pending.delete(i);
      failed.add(i);
      if (failed.size < 4) fill();
    };
    image.src = new URL(String(i).padStart(2, "0") + ".webp", cover.src).href;
    fill();
  }

  function step() {
    const delta = target - position;
    position = Math.abs(delta) <= .5 || motion.matches ? target : position + delta * (drag ? .46 : .18);
    draw();
    animation = position === target ? 0 : requestAnimationFrame(step);
  }

  function turn(n: number) {
    target = clamp(n);
    if (target !== rest) fill();
    const reset = manual && target !== rest;
    hint.textContent = reset ? "Reset view" : "Drag to rotate";
    rotate.setAttribute("aria-label", reset ? "Reset the viewing angle" : "Rotate the hand");
    if (!animation) animation = requestAnimationFrame(step);
  }

  if (!context) {
    rotate.hidden = true;
    return () => {};
  }
  view.tabIndex = 0;
  view.setAttribute("role", "slider");
  view.setAttribute("aria-label", "Viewing angle of a robotic hand holding a shuttlecock");
  view.setAttribute("aria-valuemin", "0");
  view.setAttribute("aria-valuemax", String(last));
  view.setAttribute("aria-valuenow", String(rest));

  function toggleAngle() {
    const reset = manual && target !== rest;
    manual = true;
    turn(reset ? rest : 43);
  }
  rotate.addEventListener("click", toggleAngle);
  view.addEventListener("keydown", (event) => {
    const keys: Record<string, number> = {
      ArrowRight: target + 3, ArrowLeft: target - 3, ArrowUp: target + 3,
      ArrowDown: target - 3, Home: 0, End: last, Escape: rest,
    };
    if (!Object.hasOwn(keys, event.key)) return;
    event.preventDefault();
    manual = true;
    turn(keys[event.key]);
  });
  view.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY, start: showing, moved: false };
    view.setPointerCapture(event.pointerId);
  });
  view.addEventListener("pointermove", event => {
    if (drag && drag.id === event.pointerId) {
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (!drag.moved && Math.hypot(dx, dy) < 4) return;
      manual = drag.moved = true;
      const offset = dx + (event.pointerType === "mouse" ? .5 * dy : 0);
      turn(drag.start + offset * 90 / view.clientWidth);
    } else if (!manual && !motion.matches && event.pointerType === "mouse" && Math.abs(event.movementX) + Math.abs(event.movementY) > 0) {
      turn(rest + (event.offsetX / view.clientWidth - .5) * 21 + (event.offsetY / view.clientHeight - .5) * 12);
    }
  });
  view.addEventListener("pointerup", event => {
    if (drag?.id !== event.pointerId) return;
    if (!drag.moved) toggleAngle();
    drag = undefined;
  });
  view.addEventListener("lostpointercapture", () => { drag = undefined; });
  view.addEventListener("pointerleave", () => {
    if (!manual && !drag) turn(rest);
  });

  return () => {
    if (animation) cancelAnimationFrame(animation);
    manual = false;
    animation = 0;
    drag = undefined;
    target = position = rest;
    hint.textContent = "Drag to rotate";
    rotate.setAttribute("aria-label", "Rotate the hand");
    draw();
  };
}
