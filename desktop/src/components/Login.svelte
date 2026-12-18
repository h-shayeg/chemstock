<script>
  import { onMount } from 'svelte';
  import { login } from '../lib/api.js';
  import { faDate, toFaDigits } from '../lib/format.js';
  import Flask from './Flask.svelte';
  import Logo from './Logo.svelte';

  let { onLoggedIn } = $props();

  const today = faDate(new Date());
  const version = toFaDigits(__APP_VERSION__);
  const FLAMES = [
    { symbol: 'Cu', name: 'مس', token: 'copper' },
    { symbol: 'Na', name: 'سدیم', token: 'sodium' },
    { symbol: 'Sr', name: 'استرانسیم', token: 'strontium' },
    { symbol: 'K', name: 'پتاسیم', token: 'potassium' },
    { symbol: 'Ba', name: 'باریم', token: 'barium' },
  ];

  let username = $state('');
  let password = $state('');
  let showPassword = $state(false);
  let capsOn = $state(false);
  let busy = $state(false);
  let error = $state('');
  let usernameInput;

  onMount(() => usernameInput?.focus());

  function checkCaps(event) {
    capsOn = event.getModifierState?.('CapsLock') ?? false;
  }

  async function submit(event) {
    event.preventDefault();
    error = '';
    if (!username.trim() || !password) {
      error = 'نام کاربری و رمز عبور را وارد کنید.';
      return;
    }
    busy = true;
    try {
      onLoggedIn(await login(username.trim(), password));
    } catch (err) {
      error = err.message;
      password = '';
    } finally {
      busy = false;
    }
  }
</script>

<main class="login">
  <section class="sheet" aria-labelledby="login-title">
    <div class="sheet-inner">
      <div class="sheet-head"><span>برگه‌ی ۰۰۱ · ورود</span><span>{today}</span></div>

      <div class="brand">
        <Logo />
        <div>
          <p class="brand-name">ChemStock</p>
          <p class="brand-sub">سامانه‌ی انبار مواد شیمیایی</p>
        </div>
      </div>

      <h1 id="login-title">ورود به انبار</h1>
      <p class="lead">نام کاربری و رمز عبوری را که مدیر سامانه به شما داده است وارد کنید.</p>

      <form onsubmit={submit} novalidate>
        <div class="field">
          <label for="username">نام کاربری</label>
          <input
            id="username"
            class="input"
            bind:this={usernameInput}
            bind:value={username}
            autocomplete="username"
            autocapitalize="none"
            spellcheck="false"
            dir="ltr"
          />
        </div>

        <div class="field">
          <label for="password">رمز عبور</label>
          <div class="password">
            {#if showPassword}
              <input
                id="password"
                class="input"
                type="text"
                bind:value={password}
                autocomplete="current-password"
                dir="ltr"
                onkeydown={checkCaps}
                onkeyup={checkCaps}
              />
            {:else}
              <input
                id="password"
                class="input"
                type="password"
                bind:value={password}
                autocomplete="current-password"
                dir="ltr"
                onkeydown={checkCaps}
                onkeyup={checkCaps}
              />
            {/if}
            <button
              type="button"
              class="btn ghost reveal"
              aria-pressed={showPassword}
              aria-controls="password"
              onclick={() => (showPassword = !showPassword)}
            >
              {showPassword ? 'پنهان' : 'نمایش'}
            </button>
          </div>
          {#if capsOn}<p class="hint">Caps Lock روشن است.</p>{/if}
        </div>

        {#if error}<p class="alert" role="alert">{error}</p>{/if}

        <button class="btn primary block" disabled={busy} aria-busy={busy}>
          {busy ? 'در حال ورود…' : 'ورود'}
        </button>
      </form>

      <p class="foot">نسخه‌ی {version}</p>
    </div>
  </section>

  <aside class="specimen" aria-hidden="true">
    <div class="figure">
      <ul class="notes start">
        <li style:--dot="var(--copper)">موجودی هر ماده، لحظه‌به‌لحظه</li>
        <li style:--dot="var(--sodium)">هشدار پیش از تاریخ انقضا</li>
      </ul>
      <Flask level={0.62} size={220} label="ارلن موجودی" />
      <ul class="notes end">
        <li style:--dot="var(--strontium)">کشف مواد ناسازگار در یک قفسه</li>
        <li style:--dot="var(--potassium)">داده‌ی خطر GHS از PubChem</li>
      </ul>
    </div>
    <p class="caption">شکل ۱ — ارلن موجودی: سطح مایع، مقدار باقی‌مانده را نشان می‌دهد.</p>
    <ul class="legend">
      <li class="legend-title">رنگ‌ها از آزمون شعله:</li>
      {#each FLAMES as flame (flame.symbol)}
        <li>
          <span class="swatch" style:background="var(--{flame.token})"></span>
          <b>{flame.symbol}</b>
          {flame.name}
        </li>
      {/each}
    </ul>
  </aside>
</main>

<style>
  .login {
    display: grid;
    grid-template-columns: minmax(380px, 480px) 1fr;
    min-height: 100vh;
  }

  /* An index card from the notebook, with its red margin line */
  .sheet {
    position: relative;
    display: flex;
    align-items: center;
    border-inline-end: 1px solid var(--line);
    background: var(--card);
  }

  .sheet::before {
    content: '';
    position: absolute;
    inset-block: 0;
    inset-inline-start: 2rem;
    width: 1px;
    background: color-mix(in srgb, var(--strontium) 40%, transparent);
  }

  .sheet-inner {
    width: 100%;
    padding-block: 3rem 2rem;
    padding-inline: 4rem 2.75rem;
  }

  .sheet-inner > :global(*) {
    animation: arrive 0.5s both;
  }

  .sheet-inner > :global(:nth-child(2)) {
    animation-delay: 0.05s;
  }

  .sheet-inner > :global(:nth-child(3)) {
    animation-delay: 0.1s;
  }

  .sheet-inner > :global(:nth-child(n + 4)) {
    animation-delay: 0.15s;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    margin-block-end: 2.25rem;
  }

  .brand-name {
    margin: 0;
    font-family: var(--font-mono);
    font-size: 1.05rem;
    font-weight: 500;
  }

  .brand-sub {
    margin: 0;
    color: var(--ink-2);
    font-size: 0.9rem;
  }

  h1 {
    font-size: 2rem;
  }

  .lead {
    margin-block-end: 2rem;
    color: var(--ink-2);
  }

  .password {
    display: flex;
    gap: 0.5rem;
  }

  .password .input {
    flex: 1;
  }

  .reveal {
    min-width: 5rem;
  }

  .hint {
    margin: 0.1rem 0 0;
    color: var(--sodium-ink);
    font-size: 0.82rem;
  }

  .foot {
    margin: 2.5rem 0 0;
    color: var(--ink-3);
    font-size: 0.78rem;
  }

  .specimen {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2rem;
    padding: 3rem 2rem;
  }

  .figure {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    gap: 1rem;
    width: min(100%, 820px);
  }

  .notes {
    display: grid;
    gap: 3.5rem;
    margin: 0;
    padding: 0;
    list-style: none;
    color: var(--ink-2);
    font-size: 0.95rem;
  }

  .notes li {
    position: relative;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .notes li::before {
    content: '';
    flex: none;
    width: 0.6rem;
    height: 0.6rem;
    border-radius: 50%;
    background: var(--dot);
  }

  .notes li::after {
    content: '';
    position: absolute;
    top: 50%;
    width: 2.5rem;
    border-top: 1px dashed var(--ink-3);
  }

  .notes.start li {
    padding-inline-end: 3rem;
  }

  .notes.start li::after {
    inset-inline-end: 0;
  }

  .notes.end li {
    padding-inline-start: 3rem;
  }

  .notes.end li::after {
    inset-inline-start: 0;
  }

  .caption {
    margin: 0;
    color: var(--ink-3);
    font-size: 0.82rem;
  }

  .legend {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.5rem 1.25rem;
    margin: 0;
    padding: 0.75rem 1rem;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: color-mix(in srgb, var(--card) 75%, transparent);
    list-style: none;
    color: var(--ink-2);
    font-size: 0.85rem;
  }

  .legend li {
    display: flex;
    align-items: center;
    gap: 0.4rem;
  }

  .legend-title {
    color: var(--ink);
    font-weight: 700;
  }

  .legend b {
    color: var(--ink);
    font-family: var(--font-mono);
    font-weight: 500;
  }

  .swatch {
    width: 0.85rem;
    height: 0.85rem;
    border-radius: 2px;
  }

  @keyframes arrive {
    from {
      opacity: 0;
      transform: translateY(6px);
    }
  }

  @media (max-width: 900px) {
    .login {
      grid-template-columns: 1fr;
    }

    .sheet {
      border-inline-end: 0;
    }

    .specimen {
      display: none;
    }
  }
</style>
