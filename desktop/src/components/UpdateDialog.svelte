<script>
  // "A new version is ready" and "updating" (designs approved for step 3).
  // The Windows shell downloads the update, checks its signature, stops the
  // server and runs the installer, which opens the app again.
  import { onMount } from 'svelte';
  import { cancelUpdate, installUpdate, watchUpdate } from '../lib/desktop.js';
  import { faDate, toFaDigits } from '../lib/format.js';
  import { noteItems } from '../lib/startup.js';
  import Flask from './Flask.svelte';

  let { info, onClose } = $props();

  // offer -> download -> verify -> install; or failed
  let phase = $state('offer');
  let downloaded = $state(0);
  let total = $state(null);
  let error = $state('');
  let primary = $state();

  const notes = $derived(noteItems(info.notes));
  const percent = $derived(total ? Math.min(100, Math.round((downloaded / total) * 100)) : 0);
  const megabytes = (bytes) => toFaDigits(Math.round(bytes / 1_000_000));
  const today = faDate(new Date());

  const STEPS = [
    ['download', 'دانلود'],
    ['verify', 'بررسی امضای فایل (که فایل دست‌کاری نشده باشد)'],
    ['install', 'بستن برنامه و نصب'],
    ['reopen', 'باز شدن دوباره و پشتیبان‌گیری'],
  ];
  const order = STEPS.map(([key]) => key);
  const stepState = (key) => {
    const now = order.indexOf(phase);
    const index = order.indexOf(key);
    return index < now ? 'done' : index === now ? 'current' : 'pending';
  };

  onMount(() => {
    primary?.focus();
    let stop;
    watchUpdate({
      progress: (payload) => {
        downloaded = payload.downloaded;
        total = payload.total ?? null;
      },
      stage: (stage) => (phase = stage),
      failed: (message) => {
        error = message;
        phase = 'failed';
      },
    }).then((unlisten) => (stop = unlisten));
    return () => stop?.();
  });

  async function start() {
    phase = 'download';
    try {
      await installUpdate();
    } catch (failure) {
      error = String(failure);
      phase = 'failed';
    }
  }

  async function cancel() {
    await cancelUpdate();
    onClose();
  }

  function onKeydown(event) {
    if (event.key === 'Escape' && (phase === 'offer' || phase === 'failed')) onClose();
  }
</script>

<svelte:window onkeydown={onKeydown} />

<div class="scrim">
  <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="update-title">
    <div class="card-head">
      <span>برگه‌ی ۰۰۳ · به‌روزرسانی</span>
      {#if phase === 'offer'}
        <span>{today}</span>
      {:else}
        <span dir="ltr">v{info.current_version} → v{info.version}</span>
      {/if}
    </div>

    <div class="body">
      {#if phase === 'offer'}
        <div class="heading">
          <h1 id="update-title">نسخهٔ تازهٔ ChemStock آماده است</h1>
          <div class="versions mono" dir="ltr">
            <span class="old">v{info.current_version}</span>
            <svg width="28" height="12" viewBox="0 0 28 12" aria-hidden="true"
              ><path d="M1 6h24M20 1l5 5-5 5" /></svg
            >
            <span class="new">v{info.version}</span>
          </div>
        </div>

        {#if notes.length}
          <div>
            <h2>تازه‌های این نسخه</h2>
            <ul class="notes">
              {#each notes as note, index (index)}<li>{note}</li>{/each}
            </ul>
          </div>
        {/if}

        <div class="safe">
          <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"
            ><path d="M11 2l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V5z" /><path
              d="M7.5 11l2.5 2.5 4.5-5"
            /></svg
          >
          <p>پیش از به‌روزرسانی، از همهٔ داده‌ها پشتیبان گرفته می‌شود. چیزی از دست نمی‌رود.</p>
        </div>

        <div class="actions">
          <button class="btn primary" bind:this={primary} onclick={start}>
            به‌روزرسانی و باز کردن دوباره
          </button>
          <button class="btn ghost" onclick={onClose}>بعداً</button>
        </div>

        <p class="foot">
          رایانهٔ بدون اینترنت؟ فایل نصب نسخهٔ تازه را با فلش از رایانهٔ دیگری بیاورید و اجرا
          کنید؛ پشتیبان‌گیری همان‌طور خودکار انجام می‌شود.
        </p>
      {:else if phase === 'failed'}
        <h1 id="update-title">به‌روزرسانی انجام نشد</h1>
        <p class="alert" role="alert">{error || 'فایل دانلود نشد.'}</p>
        <p class="intro">
          برنامه همان نسخهٔ قبلی می‌ماند و داده‌ها دست نخورده‌اند. دفعهٔ بعد که برنامه باز شود،
          دوباره پیشنهاد می‌شود.
        </p>
        <div class="actions">
          <button class="btn primary" bind:this={primary} onclick={onClose}>بستن</button>
        </div>
      {:else}
        <div class="progress-row">
          <Flask level={Math.max(0.1, percent / 100)} size={90} label="ارلن پیشرفت دانلود" />
          <div class="progress-text">
            <h1 id="update-title">
              {phase === 'download' ? 'در حال دانلود نسخهٔ تازه…' : 'در حال نصب نسخهٔ تازه…'}
            </h1>
            <div
              class="bar"
              role="progressbar"
              aria-label="پیشرفت دانلود"
              aria-valuemin="0"
              aria-valuemax="100"
              aria-valuenow={percent}
            >
              <div style:width="{phase === 'download' ? percent : 100}%"></div>
            </div>
            <div class="numbers">
              <span
                >{#if total}{megabytes(downloaded)} از {megabytes(total)} مگابایت{:else}{megabytes(
                    downloaded,
                  )} مگابایت{/if}</span
              >
              <strong>{toFaDigits(phase === 'download' ? percent : 100)}٪</strong>
            </div>
          </div>
        </div>

        <ol class="steps" aria-live="polite">
          {#each STEPS as [key, label] (key)}
            <li class={stepState(key)}>
              <svg viewBox="0 0 22 22" aria-hidden="true">
                {#if stepState(key) === 'done'}
                  <circle cx="11" cy="11" r="10" class="done-bg" /><path
                    d="M6.5 11.5l3 3 6-6.5"
                    class="tick"
                  />
                {:else if stepState(key) === 'current'}
                  <circle cx="11" cy="11" r="9" class="ring" /><circle
                    cx="11"
                    cy="11"
                    r="4.5"
                    class="dot"
                  />
                {:else}
                  <circle cx="11" cy="11" r="9" class="waiting" />
                {/if}
              </svg>
              <span>{label}</span>
            </li>
          {/each}
        </ol>

        <div class="actions bordered">
          {#if phase === 'download'}
            <button class="btn ghost" bind:this={primary} onclick={cancel}>لغو دانلود</button>
          {/if}
          <span class="hint">برنامه فقط هنگام نصب، چند ثانیه بسته می‌شود.</span>
        </div>
      {/if}
    </div>
  </div>
</div>

<style>
  .scrim {
    position: fixed;
    inset: 0;
    z-index: 10;
    display: grid;
    place-items: center;
    padding: 1.5rem;
    background: rgb(27 34 56 / 38%);
  }

  .dialog {
    width: 100%;
    max-width: 560px;
    background: var(--card);
    border: 1px solid var(--ink);
    border-radius: var(--radius);
    box-shadow: 0 2px 0 var(--ink);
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
    gap: 1.25rem;
    padding: 1.75rem 2rem 1.5rem;
  }

  h1 {
    margin: 0;
    font-size: 1.45rem;
    font-weight: 800;
    line-height: 1.4;
  }

  h2 {
    margin: 0 0 0.3rem;
    font-size: 0.95rem;
    font-weight: 700;
  }

  .heading {
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }

  .versions {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    align-self: flex-end;
  }

  .versions span {
    padding: 0.1rem 0.6rem;
    border: 1px solid var(--line);
    border-radius: 4px;
  }

  .versions .old {
    color: var(--ink-2);
  }

  .versions .new {
    border-color: var(--copper);
    background: var(--copper-wash);
    color: var(--copper-deep);
    font-weight: 500;
  }

  .versions path {
    fill: none;
    stroke: var(--copper);
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .notes {
    margin: 0;
    padding-inline-start: 1.25rem;
    font-size: 0.9rem;
    color: var(--ink-2);
  }

  .safe {
    display: flex;
    gap: 0.75rem;
    align-items: flex-start;
    padding: 0.75rem 0.9rem;
    border-radius: var(--radius);
    background: var(--barium-wash);
  }

  .safe svg {
    flex: 0 0 22px;
    margin-block-start: 0.1rem;
  }

  .safe path {
    fill: none;
    stroke: var(--barium-ink);
    stroke-width: 1.8;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .safe p {
    margin: 0;
    font-size: 0.9rem;
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem;
  }

  .actions.bordered {
    padding-block-start: 0.9rem;
    border-block-start: 1px dashed var(--line);
  }

  .foot,
  .hint,
  .intro {
    margin: 0;
    font-size: 0.82rem;
    color: var(--ink-2);
  }

  .foot {
    padding-block-start: 0.9rem;
    border-block-start: 1px dashed var(--line);
  }

  .progress-row {
    display: flex;
    gap: 1.5rem;
    align-items: center;
  }

  .progress-text {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }

  .bar {
    height: 10px;
    overflow: hidden;
    border: 1px solid var(--line);
    border-radius: 3px;
    background: var(--paper-2);
  }

  .bar div {
    height: 100%;
    background: var(--copper);
    transition: width 0.3s;
  }

  .numbers {
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    color: var(--ink-2);
  }

  .numbers strong {
    color: var(--copper-deep);
  }

  .steps {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }

  .steps li {
    display: flex;
    gap: 0.75rem;
    align-items: center;
    color: var(--ink-3);
  }

  .steps svg {
    width: 20px;
    height: 20px;
    flex: 0 0 20px;
  }

  .steps .current {
    color: var(--copper-deep);
    font-weight: 700;
  }

  .steps .done {
    color: var(--barium-ink);
  }

  .done-bg {
    fill: var(--barium-wash);
  }

  .tick {
    fill: none;
    stroke: var(--barium-ink);
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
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

  .waiting {
    fill: none;
    stroke: var(--ink-3);
    stroke-width: 1.5;
    stroke-dasharray: 3 3;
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

    .bar div {
      transition: none;
    }
  }
</style>
