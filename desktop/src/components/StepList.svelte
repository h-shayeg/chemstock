<script>
  // Steps with a mark each: done (tick), current (pulsing dot), failed (cross)
  // or pending (dashed ring). Used by the getting-ready screen and the update
  // dialog. steps: [{ key, label, state, detail }]; statuses adds the line
  // under each label ("انجام شد", with the detail).
  let { steps, statuses = false } = $props();
</script>

<ol class="steps" aria-live="polite">
  {#each steps as step (step.key)}
    <li class={step.state}>
      <svg class="mark" viewBox="0 0 22 22" aria-hidden="true">
        {#if step.state === 'done'}
          <circle cx="11" cy="11" r="10" class="done-bg" />
          <path d="M6.5 11.5l3 3 6-6.5" class="line tick" />
        {:else if step.state === 'current'}
          <circle cx="11" cy="11" r="9" class="ring" />
          <circle cx="11" cy="11" r="4.5" class="dot" />
        {:else if step.state === 'failed'}
          <circle cx="11" cy="11" r="10" class="failed-bg" />
          <path d="M7.5 7.5l7 7m0-7l-7 7" class="line cross" />
        {:else}
          <circle cx="11" cy="11" r="9" class="waiting" />
        {/if}
      </svg>
      <span class="text">
        <span class="label">{step.label}</span>
        {#if statuses && step.state === 'done'}
          <span class="status"
            >انجام شد{#if step.detail}
              · <bdi class="mono detail">{step.detail}</bdi>{/if}</span
          >
        {:else if statuses && step.state === 'current'}
          <span class="status">در حال انجام…</span>
        {:else if statuses && step.state === 'failed'}
          <span class="status">انجام نشد</span>
        {/if}
      </span>
    </li>
  {/each}
</ol>

<style>
  .steps {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }

  li {
    display: flex;
    gap: 0.75rem;
    align-items: flex-start;
  }

  .mark {
    flex: 0 0 22px;
    width: 22px;
    height: 22px;
    margin-block-start: 0.15rem;
  }

  .text {
    display: flex;
    flex-direction: column;
  }

  .label {
    font-weight: 600;
  }

  .status {
    font-size: 0.82rem;
  }

  .detail {
    font-size: 0.75rem;
    color: var(--ink-2);
  }

  .line {
    fill: none;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .done-bg {
    fill: var(--barium-wash);
  }

  .tick {
    stroke: var(--barium-ink);
  }

  .done .status {
    color: var(--barium-ink);
  }

  .ring {
    fill: none;
    stroke: var(--copper);
    stroke-width: 2;
  }

  .dot {
    fill: var(--copper);
    animation: pulse 1s ease-in-out infinite alternate;
  }

  .current .label {
    font-weight: 700;
  }

  .current .label,
  .current .status {
    color: var(--copper-deep);
  }

  .failed-bg {
    fill: var(--strontium-wash);
  }

  .cross {
    stroke: var(--strontium);
  }

  .failed .label,
  .failed .status {
    color: var(--strontium);
  }

  .waiting {
    fill: none;
    stroke: var(--ink-3);
    stroke-width: 1.5;
    stroke-dasharray: 3 3;
  }

  .pending .label {
    font-weight: 500;
    color: var(--ink-3);
  }

  @keyframes pulse {
    from {
      opacity: 0.35;
    }
    to {
      opacity: 1;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .dot {
      animation: none;
    }
  }
</style>
