<script>
  // "Getting ready": shown by the Windows app while its server starts
  // (design approved for step 3). The steps come from lib/startup.js.
  import { faDate } from '../lib/format.js';
  import { startupLevel, startupSteps, startupText } from '../lib/startup.js';
  import Flask from './Flask.svelte';
  import Logo from './Logo.svelte';
  import StepList from './StepList.svelte';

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

          <StepList {steps} statuses />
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

  @media (max-width: 560px) {
    .columns {
      flex-direction: column;
      align-items: center;
    }
  }
</style>
