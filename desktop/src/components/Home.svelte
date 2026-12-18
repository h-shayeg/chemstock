<script>
  // Placeholder workbench; the dashboard replaces it in step 4.
  import { faDate, roleLabel } from '../lib/format.js';
  import Flask from './Flask.svelte';
  import Logo from './Logo.svelte';

  let { user, onLogout } = $props();

  const name = $derived(user.full_name || user.username);
  const today = faDate(new Date());
</script>

<header class="topbar">
  <div class="brand">
    <Logo small />
    <span>انبار مواد شیمیایی</span>
  </div>
  <div class="who">
    <span>{name}</span>
    <span class="badge">{roleLabel(user.role)}</span>
    <button class="btn ghost" onclick={onLogout}>خروج</button>
  </div>
</header>

<main class="page">
  <div class="sheet-head"><span>برگه‌ی ۰۰۲ · میز کار</span><span>{today}</span></div>
  <h1>سلام، {name}</h1>

  <section class="empty">
    <Flask level={0.3} tone="potassium" size={110} label="ارلن نیمه‌پر" />
    <div>
      <h2>میز کار در حال ساخت است</h2>
      <p>داشبورد موجودی، هشدارها و فهرست مواد در قدم‌های بعدی به این صفحه اضافه می‌شوند.</p>
    </div>
  </section>
</main>

<style>
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.75rem 1.5rem;
    border-block-end: 1px solid var(--line);
    background: var(--card);
  }

  .brand,
  .who {
    display: flex;
    align-items: center;
    gap: 0.75rem;
  }

  .brand span {
    font-weight: 700;
  }

  .page {
    max-width: 960px;
    margin: 0 auto;
    padding: 2.5rem 1.5rem;
  }

  h1 {
    margin-block-end: 1.5rem;
    font-size: 1.8rem;
  }

  .empty {
    display: flex;
    align-items: center;
    gap: 2rem;
    padding: 2rem;
    border: 1px dashed var(--line);
    border-radius: var(--radius);
    background: var(--card);
  }

  .empty h2 {
    font-size: 1.15rem;
  }

  .empty p {
    margin: 0;
    color: var(--ink-2);
  }
</style>
