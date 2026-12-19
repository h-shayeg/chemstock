<script>
  // "Getting ready": shown by the Windows app while its server starts
  // (design approved for step 3). The steps come from lib/startup.js.
  import { faDate } from '../lib/format.js';
  import { startupLevel, startupSteps, startupText } from '../lib/startup.js';
  import Flask from './Flask.svelte';
  import Logo from './Logo.svelte';

  let { startup } = $props();

  const steps = $derived(startupSteps(startup));
  const text = $derived(startupText(startup));
  const level = $derived(startupLevel(steps));
  const today = faDate(new Date());
</script>

<div class="screen">
  <main class="card" aria-busy={!startup?.failed}>
    <div class="card-head"><span>برگه‌ی ۰۰۰ · آماده‌سازی</span><span>{today}</span></div>

    <div class="body">
      <Logo />

      <div class="columns">
        <figure>
          <Flask
            {level}
            tone={startup?.failed ? 'strontium' : 'copper'}
            size={130}
            label="ارلن آماده‌سازی"
          />
          <figcaption>شکل ۱ — آماده‌سازی؛ ارلن با هر مرحله پرتر می‌شود.</figcaption>
        </figure>

        <div class="steps-column">
          <h1>{text.title}</h1>
          <p class="intro">{text.intro}</p>

          <ol class="steps" aria-live="polite">
            {#each steps as step (step.key)}
              <li class={step.state}>
                <span class="mark" aria-hidden="true">
                  {#if step.state === 'done'}
                    <svg viewBox="0 0 22 22"
                      ><circle cx="11" cy="11" r="10" class="done-bg" /><path
                        d="M6.5 11.5l3 3 6-6.5"
                        class="tick"
                      /></svg
                    >
                  {:else if step.state === 'current'}
                    <svg viewBox="0 0 22 22"
                      ><circle cx="11" cy="11" r="9" class="ring" /><circle
                        cx="11"
                        cy="11"
                        r="4.5"
                        class="dot"
                      /></svg
                    >
                  {:else if step.state === 'failed'}
                    <svg viewBox="0 0 22 22"
                      ><circle cx="11" cy="11" r="10" class="failed-bg" /><path
                        d="M7.5 7.5l7 7m0-7l-7 7"
                        class="cross"
                      /></svg
                    >
                  {:else}
                    <svg viewBox="0 0 22 22"><circle cx="11" cy="11" r="9" class="waiting" /></svg>
                  {/if}
                </span>
                <span class="text">
                  <span class="label">{step.label}</span>
                  {#if step.state === 'done'}
                    <span class="status"
                      >انجام شد{#if step.detail}
                        · <bdi class="mono">{step.detail}</bdi>{/if}</span
                    >
                  {:else if step.state === 'current'}
                    <span class="status">در حال انجام…</span>
                  {:else if step.state === 'failed'}
                    <span class="status">انجام نشد</span>
                  {/if}
                </span>
              </li>
            {/each}
          </ol>
        </div>
      </div>

      <p class="foot">
        لطفاً برنامه را نبندید. اگر کاری بیش از دو دقیقه طول بکشد، علتش در پوشهٔ
        <bdi class="mono">ChemStockData\logs</bdi> نوشته می‌شود.
      </p>
    </div>
  </main>
</div>

<style>
  .screen {
    min-height: 100vh;
    display: grid;
    place-items: center;
    padding: 3rem 1.5rem;
  }

  .card {
    width: 100%;
    max-width: 600px;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: var(--radius);
  }

  .card-head {
    display: flex;
    justify-content: space-between;
    padding: 0.6rem 1.75rem;
    border-block-end: 1px solid var(--line);
    font-family: var(--font-mono);
    font-size: 0.82rem;
    color: var(--ink-2);
  }

  .body {
    display: flex;
    flex-direction: column;
    gap: 1.75rem;
    padding: 2rem 2.5rem 1.75rem;
  }

  .columns {
    display: flex;
    gap: 2rem;
    align-items: flex-start;
  }

  figure {
    flex: 0 0 150px;
    margin: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.5rem;
  }

  figcaption {
    font-size: 0.75rem;
    color: var(--ink-2);
    text-align: center;
  }

  .steps-column {
    flex: 1 1 auto;
    min-width: 0;
  }

  h1 {
    margin: 0 0 0.4rem;
    font-size: 1.5rem;
    font-weight: 800;
    line-height: 1.4;
  }

  .intro {
    margin: 0 0 0.9rem;
    font-size: 0.9rem;
    color: var(--ink-2);
  }

  .steps {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.65rem;
  }

  .steps li {
    display: flex;
    gap: 0.75rem;
    align-items: flex-start;
  }

  .mark svg {
    width: 22px;
    height: 22px;
    margin-block-start: 0.15rem;
    flex: 0 0 22px;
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

  .status .mono {
    font-size: 0.75rem;
    color: var(--ink-2);
  }

  .done-bg {
    fill: var(--barium-wash);
  }

  .tick,
  .cross {
    fill: none;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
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

  .current .label,
  .current .status {
    color: var(--copper-deep);
  }

  .current .label {
    font-weight: 700;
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

  .foot {
    margin: 0;
    padding-block-start: 1rem;
    border-block-start: 1px dashed var(--line);
    font-size: 0.82rem;
    color: var(--ink-2);
  }

  .foot .mono {
    font-size: 0.75rem;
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

  @media (max-width: 560px) {
    .columns {
      flex-direction: column;
      align-items: center;
    }
  }
</style>
