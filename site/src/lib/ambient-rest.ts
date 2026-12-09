/**
 * Adapted from sibling repo `noceremony/src/ambient-rest.ts`:
 * A resting page draws nothing.
 *
 * After REST_AFTER_MS (4s) without user input—or when the tab is hidden/blurred—
 * every ambient CSS animation and registered rAF observer parks cleanly so
 * Chrome produces zero wasted frames on large/DisplayLink monitors.
 * Any pointer, scroll, or key input wakes the observatory immediately.
 */

const REST_AFTER_MS = 4000;
const LONG_MS = 10_000;
const INPUTS = ["pointermove", "pointerdown", "keydown", "wheel", "touchstart", "scroll"] as const;

type Parked = { long: boolean; startTime: CSSNumberish | null };
type RestListener = (resting: boolean) => void;

function isAmbient(animation: Animation): boolean {
  const timing = animation.effect?.getComputedTiming();
  if (!timing) return false;
  return timing.iterations === Infinity || Number(timing.activeDuration) > LONG_MS;
}

export interface AmbientRestController {
  isResting: () => boolean;
  onRestChange: (listener: RestListener) => void;
}

export function wireAmbientRest(): AmbientRestController {
  const parked = new Map<Animation, Parked>();
  const listeners = new Set<RestListener>();
  let lastInput = performance.now();
  let idle = false;
  let timer = 0;

  const resting = () => idle || document.hidden;

  const notify = () => {
    const r = resting();
    document.documentElement.classList.toggle("at-rest", r);
    for (const fn of listeners) fn(r);
  };

  const park = (animation: Animation) => {
    const long = animation.effect!.getComputedTiming().iterations !== Infinity;
    parked.set(animation, { long, startTime: animation.startTime });
    animation.pause();
  };

  const unpark = (animation: Animation, entry: Parked) => {
    parked.delete(animation);
    if (animation.playState !== "paused") return;
    if (entry.long && entry.startTime !== null) animation.startTime = entry.startTime;
    else animation.play();
  };

  const sync = () => {
    const r = resting();
    for (const [animation, entry] of parked) {
      const target = (animation.effect as KeyframeEffect | null)?.target;
      if (!target?.isConnected || animation.playState === "idle" || animation.playState === "finished") {
        parked.delete(animation);
      } else if (!r) {
        unpark(animation, entry);
      }
    }
    if (r) {
      for (const animation of document.getAnimations()) {
        if (parked.has(animation) || animation.playState !== "running" || !isAmbient(animation)) continue;
        park(animation);
      }
    }
    notify();
  };

  const schedule = (delay: number) => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      const quiet = performance.now() - lastInput;
      if (quiet < REST_AFTER_MS) return schedule(REST_AFTER_MS - quiet);
      idle = true;
      sync();
    }, delay);
  };

  const onInput = () => {
    lastInput = performance.now();
    if (!idle) return;
    idle = false;
    schedule(REST_AFTER_MS);
    sync();
  };

  for (const type of INPUTS) {
    window.addEventListener(type, onInput, { capture: true, passive: true });
  }
  window.addEventListener("focus", () => {
    idle = true;
    onInput();
  });
  window.addEventListener("blur", () => {
    window.clearTimeout(timer);
    idle = true;
    sync();
  });
  document.addEventListener("visibilitychange", sync);

  let sweep = 0;
  document.addEventListener(
    "animationstart",
    () => {
      if (sweep || !resting()) return;
      sweep = requestAnimationFrame(() => {
        sweep = 0;
        sync();
      });
    },
    true,
  );

  schedule(REST_AFTER_MS);

  return {
    isResting: resting,
    onRestChange: (listener: RestListener) => {
      listeners.add(listener);
      listener(resting());
    },
  };
}
