<script>
  // The workbench: the store at a glance (approved design, step 4).
  import { onMount } from 'svelte';
  import {
    listChemicals,
    listExpiring,
    listInventory,
    listLowStock,
    listStorageConflicts,
  } from '../lib/api.js';
  import { expiryStatus, stockText, stockTotals } from '../lib/chemicals.js';
  import { faNumber } from '../lib/format.js';
  import { href } from '../lib/routes.js';
  import ElementTile from './ElementTile.svelte';
  import Formula from './Formula.svelte';
  import Panel from './Panel.svelte';
  import SheetHead from './SheetHead.svelte';

  let { user } = $props();

  let data = $state(null);
  let error = $state('');
  const name = $derived(user.full_name || user.username);

  onMount(async () => {
    try {
      const [chemicals, items, expiring, low, conflicts] = await Promise.all([
        listChemicals(),
        listInventory(),
        listExpiring(30),
        listLowStock(),
        listStorageConflicts(),
      ]);
      const byId = new Map(chemicals.map((chemical) => [chemical.id, chemical]));
      const stockOf = (id) =>
        stockText(stockTotals(items.filter((item) => item.chemical_id === id)));
      data = {
        stats: [
          { code: 'Ch', value: chemicals.length, label: 'مادهٔ شیمیایی', href: href.chemicals },
          { code: 'Bt', value: items.length, label: 'بطری در انبار' },
          { code: 'Ex', value: expiring.length, label: 'رو به انقضا (۳۰ روز)', tone: 'soon' },
          { code: 'Lw', value: low.length, label: 'کمبود موجودی', tone: 'danger' },
          { code: 'Cf', value: conflicts.length, label: 'تداخل انبارش', tone: 'danger' },
        ],
        expiring: expiring.slice(0, 5).map((item) => {
          const status = expiryStatus(item.days_until_expiry);
          const urgent = status.tone === 'expired' || item.days_until_expiry <= 7;
          return { ...item, chemical: byId.get(item.chemical_id), status, urgent };
        }),
        recent: [...chemicals]
          .sort((a, b) => b.created_at.localeCompare(a.created_at))
          .slice(0, 4)
          .map((chemical) => ({ chemical, stock: stockOf(chemical.id) })),
      };
    } catch (failure) {
      error = failure.message;
    }
  });
</script>

<SheetHead sheet="۰۰۲" title="میز کار" />
<h1>سلام، {name}</h1>
<p class="muted lead">وضعیت انبار امروز، در یک نگاه.</p>

{#if error}
  <p class="alert" role="alert">{error}</p>
{:else if !data}
  <p class="muted">در حال بارگذاری…</p>
{:else}
  <section class="stats" aria-label="خلاصهٔ انبار">
    {#each data.stats as stat (stat.code)}
      <svelte:element
        this={stat.href ? 'a' : 'div'}
        href={stat.href}
        class="stat {stat.value ? (stat.tone ?? '') : ''}"
        class:lift={stat.href}
      >
        <span class="code mono" dir="ltr">{stat.code}</span>
        <span class="value">{faNumber(stat.value)}</span>
        <span class="label">{stat.label}</span>
      </svelte:element>
    {/each}
  </section>

  <div class="panels">
    <Panel title="نزدیک‌ترین انقضاها">
      {#snippet aside()}۳۰ روز آینده{/snippet}
      {#if data.expiring.length}
        <ul class="expiring">
          {#each data.expiring as item (item.id)}
            <li>
              <a href={href.chemical(item.chemical_id)} class="what">
                {item.chemical?.name ?? ''}
                {#if item.chemical?.formula}<Formula formula={item.chemical.formula} />{/if}
              </a>
              <span class="where">{item.location || '—'}</span>
              <span class="chip {item.urgent ? 'urgent' : 'soon'}">{item.status.label}</span>
            </li>
          {/each}
        </ul>
      {:else}
        <p class="empty muted">در ۳۰ روز آینده بطری‌ای منقضی نمی‌شود.</p>
      {/if}
    </Panel>

    <Panel title="تازه‌ترین مواد">
      {#snippet aside()}<a href={href.chemicals}>همهٔ مواد</a>{/snippet}
      {#if data.recent.length}
        <div class="recent">
          {#each data.recent as entry (entry.chemical.id)}
            <ElementTile
              chemical={entry.chemical}
              stock={entry.stock}
              size="sm"
              href={href.chemical(entry.chemical.id)}
            />
          {/each}
        </div>
      {:else}
        <p class="empty muted">
          هنوز ماده‌ای ثبت نشده. از بخش <a href={href.chemicals}>مواد</a> اولی را اضافه کنید.
        </p>
      {/if}
    </Panel>
  </div>
{/if}

<style>
  h1 {
    margin: 0;
    font-size: 1.85rem;
  }

  .lead {
    margin: 0.25rem 0 1.5rem;
  }

  .stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 1rem;
    margin-block-end: 1.5rem;
  }

  .stat {
    display: flex;
    flex-direction: column;
    padding: 0.75rem 1rem 0.85rem;
    border: 1.5px solid var(--ink);
    border-radius: var(--radius);
    background: var(--card);
    color: var(--ink);
    text-decoration: none;
  }

  .code {
    align-self: flex-end;
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--ink-2);
  }

  .value {
    font-size: 2.3rem;
    font-weight: 800;
    line-height: 1.2;
  }

  .label {
    font-size: 0.88rem;
    color: var(--ink-2);
  }

  .stat.soon {
    border-color: var(--sodium-ink);
    background: var(--sodium-wash);
  }

  .stat.soon .code,
  .stat.soon .value {
    color: var(--sodium-ink);
  }

  .stat.danger {
    border-color: var(--strontium);
    background: var(--strontium-wash);
  }

  .stat.danger .code,
  .stat.danger .value {
    color: var(--strontium);
  }

  .stat.soon .label,
  .stat.danger .label {
    color: var(--ink);
  }

  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 1.25rem;
    align-items: start;
  }

  .expiring {
    list-style: none;
    margin: 0;
    padding: 0.25rem 1.25rem 0.5rem;
  }

  .expiring li {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding-block: 0.6rem;
    border-block-end: 1px dashed var(--line);
  }

  .expiring li:last-child {
    border-block-end: 0;
  }

  .what {
    flex: 1;
    font-weight: 600;
    color: var(--ink);
    text-decoration: none;
  }

  .what :global(.mono) {
    margin-inline-start: 0.3rem;
    font-size: 0.82rem;
    font-weight: 500;
    color: var(--ink-2);
  }

  .where {
    font-size: 0.82rem;
    color: var(--ink-2);
  }

  .recent {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
    padding: 1rem 1.25rem 1.25rem;
  }

  .empty {
    margin: 0;
    padding: 1rem 1.25rem;
  }
</style>
