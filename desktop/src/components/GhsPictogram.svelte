<script>
  // A GHS hazard pictogram: a red-bordered diamond with a simplified symbol
  // for each code from GHS01 (explosive) to GHS09 (environment).
  let { code, label, size = 88 } = $props();
</script>

<svg width={size} height={size} viewBox="0 0 100 100" role="img" aria-label="{code}: {label}">
  <rect x="17" y="17" width="66" height="66" transform="rotate(45 50 50)" class="diamond" />
  <g class="symbol">
    {#if code === 'GHS01'}
      <circle cx="50" cy="58" r="9" />
      <path d="M50 33v10M36 40l7 7M64 40l-7 7M31 56h9M60 56h9" class="line" /><path
        d="M38 70l-4 4M62 70l4 4"
        class="line"
      />
    {:else if code === 'GHS02'}
      <path d="M50 30c8 9 13 15 13 24a13 13 0 0 1-26 0c0-6 4-10 7-13 0 5 2 8 5 8 0-7-2-12 1-19z" />
      <rect x="32" y="68" width="36" height="4" />
    {:else if code === 'GHS03'}
      <path d="M50 28c6 6 9 10 9 16a9 9 0 0 1-18 0c0-4 3-7 5-9 0 3 1 5 3 5 0-5-1-8 1-12z" />
      <circle cx="50" cy="59" r="9" class="ring" />
      <rect x="32" y="70" width="36" height="4" />
    {:else if code === 'GHS04'}
      <rect x="34" y="41" width="32" height="18" rx="9" transform="rotate(-20 50 50)" />
      <rect x="62" y="30" width="6" height="8" transform="rotate(-20 50 50)" />
    {:else if code === 'GHS05'}
      <path d="M30 30l10-6 3 5-10 6zM57 29l10 6-3 5-10-6z" />
      <circle cx="36" cy="44" r="2.4" /><circle cx="37" cy="50" r="2" />
      <circle cx="62" cy="44" r="2.4" /><circle cx="61" cy="50" r="2" />
      <path d="M27 58h18v4h-4l-2-3-2 3h-10zM55 57c2-1 6-1 10 0l4 2v5H53v-3c0-2 1-3 2-4z" />
      <rect x="24" y="66" width="52" height="3" />
    {:else if code === 'GHS06'}
      <circle cx="50" cy="43" r="10" />
      <circle cx="46" cy="42" r="2.5" class="hole" /><circle cx="54" cy="42" r="2.5" class="hole" />
      <path d="M35 56l30 14M65 56L35 70" class="line" />
    {:else if code === 'GHS07'}
      <rect x="46" y="30" width="8" height="26" rx="3" />
      <circle cx="50" cy="66" r="4.5" />
    {:else if code === 'GHS08'}
      <circle cx="50" cy="32" r="5" />
      <path d="M36 72V50c0-6 6-10 14-10s14 4 14 10v22z" />
      <path d="M50 50l2.5 6 6 .5-4.5 4 1.5 6-5.5-3.2-5.5 3.2 1.5-6-4.5-4 6-.5z" class="hole" />
    {:else if code === 'GHS09'}
      <path d="M36 66V44M36 50l-6-6M36 46l6-7M36 56l7-4" class="line" />
      <path d="M50 62c5-5 13-5 18 0-5 5-13 5-18 0zM68 62l5-4v8z" />
      <rect x="28" y="68" width="46" height="3" />
    {:else}
      <text x="50" y="55" text-anchor="middle" font-size="12">{code}</text>
    {/if}
  </g>
</svg>

<style>
  .diamond {
    fill: var(--ghs-paper);
    stroke: var(--ghs-red);
    stroke-width: 7;
  }

  .symbol {
    fill: var(--ghs-ink);
  }

  .line,
  .ring {
    fill: none;
    stroke: var(--ghs-ink);
    stroke-width: 4;
  }

  .line {
    stroke-linecap: round;
  }

  .hole {
    fill: var(--ghs-paper);
  }
</style>
