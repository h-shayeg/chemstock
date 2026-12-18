<script>
  // An Erlenmeyer flask whose liquid level shows how much is left (0 to 1).
  import { onMount } from 'svelte';

  let { level = 0.5, tone = 'copper', size = 120, label } = $props();

  const uid = `flask-${Math.random().toString(36).slice(2, 9)}`;
  const GLASS = 'M48 10 H72 V52 L105 136 Q109 148 97 148 H23 Q11 148 15 136 L48 52 Z';
  const EMPTY = 146;

  let poured = $state(false);
  const fill = $derived(Math.min(1, Math.max(0, level)));
  const target = $derived(EMPTY - fill * 104);
  const surface = $derived(poured ? target : EMPTY);
  const depth = $derived(EMPTY - target);

  // Pour the liquid in once the flask is on screen.
  onMount(() => {
    const frame = requestAnimationFrame(() => (poured = true));
    return () => cancelAnimationFrame(frame);
  });
</script>

<svg
  class="flask"
  width={size}
  height={(size * 4) / 3}
  viewBox="0 0 120 160"
  role="img"
  aria-label={label}
  style:--tone="var(--{tone})"
>
  <defs>
    <clipPath id="{uid}-glass"><path d={GLASS} /></clipPath>
    <linearGradient id="{uid}-liquid" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color: var(--tone); stop-opacity: 0.55" />
      <stop offset="0.6" style="stop-color: var(--tone); stop-opacity: 0.85" />
    </linearGradient>
  </defs>

  <g clip-path="url(#{uid}-glass)">
    <rect class="inside" width="120" height="160" />
    <g class="liquid" style:transform="translateY({surface}px)">
      <path
        class="wave"
        d="M0 0 q15 -5 30 0 t30 0 t30 0 t30 0 t30 0 t30 0 t30 0 t30 0 V170 H0 Z"
        fill="url(#{uid}-liquid)"
      />
      {#if poured && depth > 12}
        {#each [44, 60, 72] as x, i (x)}
          <circle
            class="bubble"
            cx={x}
            cy={Math.max(8, depth * 0.75)}
            r={1.6 + i * 0.4}
            style:--rise="{-Math.max(6, depth * 0.6)}px"
            style:animation-delay="{i * 1.1}s"
          />
        {/each}
      {/if}
    </g>
  </g>

  <g class="ticks">
    <line x1="43" y1="72" x2="51" y2="72" />
    <line x1="35" y1="92" x2="43" y2="92" />
    <line x1="27" y1="112" x2="35" y2="112" />
    <line x1="21" y1="128" x2="29" y2="128" />
  </g>
  <path class="glass" d={GLASS} />
  <rect class="glass rim" x="42" y="4" width="36" height="7" rx="2" />
</svg>

<style>
  .flask {
    display: block;
    overflow: visible;
  }

  .inside {
    fill: var(--card);
  }

  .glass {
    fill: none;
    stroke: var(--ink);
    stroke-width: 2.2;
    stroke-linejoin: round;
  }

  .rim {
    fill: var(--card);
  }

  .ticks line {
    stroke: var(--ink-3);
    stroke-width: 1.2;
  }

  .liquid {
    transition: transform 1.4s cubic-bezier(0.2, 0.7, 0.2, 1);
  }

  .wave {
    animation: wave 5s linear infinite;
  }

  .bubble {
    fill: var(--card);
    opacity: 0;
    animation: rise 3.3s ease-in infinite;
  }

  @keyframes wave {
    to {
      transform: translateX(-60px);
    }
  }

  @keyframes rise {
    0% {
      transform: translateY(0);
      opacity: 0;
    }
    15% {
      opacity: 0.85;
    }
    100% {
      transform: translateY(var(--rise));
      opacity: 0;
    }
  }
</style>
