<script>
  // The chemicals as periodic-table tiles, with search and order
  // (approved design, step 4). The API has no search, so it runs here.
  import { onMount } from 'svelte';
  import { listChemicals, listInventory, listLowStock } from '../lib/api.js';
  import {
    STORAGE_GROUPS,
    daysUntil,
    matchesSearch,
    sortChemicals,
    stockText,
    stockTotals,
  } from '../lib/chemicals.js';
  import { canChange, faNumber } from '../lib/format.js';
  import { href } from '../lib/routes.js';
  import ElementTile from './ElementTile.svelte';
  import SheetHead from './SheetHead.svelte';

  let { user } = $props();

  let chemicals = $state(null);
  let stock = $state(new Map());
  let error = $state('');
  let query = $state('');
  let order = $state('name');

  const shown = $derived(
    chemicals
      ? sortChemicals(
          chemicals.filter((c) => matchesSearch(c, query)),
          order,
          stock,
        )
      : [],
  );

  onMount(async () => {
    try {
      const [list, items, low] = await Promise.all([
        listChemicals(),
        listInventory(),
        listLowStock(),
      ]);
      const lowIds = new Set(low.map((report) => report.chemical_id));
      const byChemical = new Map();
      for (const item of items) {
        byChemical.set(item.chemical_id, [...(byChemical.get(item.chemical_id) ?? []), item]);
      }
      stock = new Map(
        list.map((chemical) => {
          const own = byChemical.get(chemical.id) ?? [];
          const days = own.map((item) => daysUntil(item.expiry_date)).filter((d) => d !== null);
          return [
            chemical.id,
            {
              totals: stockTotals(own),
              low: lowIds.has(chemical.id),
              soonest: days.length ? Math.min(...days) : null,
            },
          ];
        }),
      );
      chemicals = list;
    } catch (failure) {
      error = failure.message;
    }
  });

  function flag(entry) {
    if (entry?.low) return { tone: 'low', label: 'کمبود' };
    if (entry?.soonest == null || entry.soonest > 30) return null;
    if (entry.soonest < 0) return { tone: 'expired', label: 'منقضی' };
    return { tone: 'soon', label: `انقضا ${faNumber(entry.soonest)} روز` };
  }
</script>

<SheetHead sheet="۰۰۴" title="مواد" />
<div class="heading">
  <div>
    <h1>مواد شیمیایی</h1>
    {#if chemicals}
      <p class="muted count">
        {faNumber(chemicals.length)} ماده{#if query.trim()}
          · {faNumber(shown.length)} مورد پیدا شد{/if}
      </p>
    {/if}
  </div>
  {#if canChange(user.role)}<a class="btn primary" href={href.newChemical}>افزودن ماده</a>{/if}
</div>

<div class="tools">
  <div class="field search">
    <label for="chemical-search">جست‌وجو</label>
    <input
      id="chemical-search"
      class="input"
      type="search"
      placeholder="نام، فرمول یا شمارهٔ CAS"
      bind:value={query}
    />
  </div>
  <div class="field">
    <label for="chemical-order">ترتیب</label>
    <select id="chemical-order" class="input" bind:value={order}>
      <option value="name">نام</option>
      <option value="newest">تازه‌ترین</option>
      <option value="lowest">کمترین موجودی</option>
    </select>
  </div>
</div>

<ul class="legend" aria-label="گروه انبارش">
  <li class="legend-title">گروه انبارش:</li>
  {#each Object.entries(STORAGE_GROUPS) as [group, label] (group)}
    <li><span class="swatch store-{group}" aria-hidden="true"></span>{label}</li>
  {/each}
</ul>

{#if error}
  <p class="alert" role="alert">{error}</p>
{:else if !chemicals}
  <p class="muted">در حال بارگذاری…</p>
{:else if !chemicals.length}
  <p class="muted">هنوز ماده‌ای ثبت نشده. با «افزودن ماده» اولی را ثبت کنید.</p>
{:else if !shown.length}
  <p class="muted">چیزی با «{query}» پیدا نشد.</p>
{:else}
  <div class="grid">
    {#each shown as chemical (chemical.id)}
      <ElementTile
        {chemical}
        stock={stockText(stock.get(chemical.id)?.totals)}
        flag={flag(stock.get(chemical.id))}
        href={href.chemical(chemical.id)}
      />
    {/each}
  </div>
{/if}

<style>
  .heading {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
    margin-block-end: 1.25rem;
  }

  h1 {
    margin: 0;
    font-size: 1.85rem;
  }

  .count {
    margin: 0.15rem 0 0;
  }

  .heading .btn {
    text-decoration: none;
  }

  .tools {
    display: flex;
    flex-wrap: wrap;
    gap: 0 0.75rem;
  }

  .search {
    flex: 1 1 320px;
  }

  .legend {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem 1.1rem;
    margin: 0 0 1.25rem;
    padding: 0;
    font-size: 0.82rem;
    color: var(--ink-2);
  }

  .legend li {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
  }

  .legend-title {
    font-weight: 600;
    color: var(--ink);
  }

  .swatch {
    width: 12px;
    height: 12px;
    border: 1px solid var(--ink);
    border-radius: 2px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 0.9rem;
  }
</style>
