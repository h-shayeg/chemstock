<script>
  // One chemical: its tile and data, GHS safety data from PubChem and its
  // bottles, read-only until the bottles step (approved design, step 4).
  import { onMount } from 'svelte';
  import { getChemical, getGhs, listInventory, setHazardClasses } from '../lib/api.js';
  import {
    GHS_LABELS,
    HAZARD_LABELS,
    STORAGE_GROUPS,
    daysUntil,
    expiryStatus,
    isBelowReorder,
    quantityText,
    stockText,
    stockTotals,
    storageGroup,
  } from '../lib/chemicals.js';
  import { canChange, faIsoDate } from '../lib/format.js';
  import { href } from '../lib/routes.js';
  import ElementTile from './ElementTile.svelte';
  import Formula from './Formula.svelte';
  import GhsPictogram from './GhsPictogram.svelte';
  import Panel from './Panel.svelte';
  import SheetHead from './SheetHead.svelte';

  let { id, user } = $props();

  let chemical = $state(null);
  let items = $state([]);
  let error = $state('');
  let ghs = $state(null);
  let ghsError = $state('');
  let copied = $state(false);
  let saving = $state(false);

  const totals = $derived(stockTotals(items));
  const below = $derived(chemical ? isBelowReorder(chemical, totals) : null);
  const group = $derived(storageGroup(chemical?.hazard_classes));
  const suggestions = $derived(
    (ghs?.suggested_hazard_classes ?? []).filter(
      (name) => name !== 'unclassified' && !chemical?.hazard_classes.includes(name),
    ),
  );

  const GHS_STATUS = {
    not_classified: 'طبق PubChem، این ماده خطر GHS ندارد.',
    no_data: 'PubChem برای این ماده دادهٔ GHS ندارد.',
    not_found: 'این شمارهٔ CAS در PubChem پیدا نشد.',
  };

  onMount(async () => {
    try {
      [chemical, items] = await Promise.all([getChemical(id), listInventory(id)]);
    } catch (failure) {
      error = failure.message;
      return;
    }
    if (!chemical.cas_number) return;
    try {
      ghs = await getGhs(id);
    } catch {
      ghsError = 'PubChem در دسترس نیست. اتصال اینترنت را بررسی کنید.';
    }
  });

  async function copyCas() {
    try {
      await navigator.clipboard.writeText(chemical.cas_number);
      copied = true;
      setTimeout(() => (copied = false), 1500);
    } catch {
      // No clipboard access: nothing to do; the number is on screen.
    }
  }

  async function addSuggestions() {
    saving = true;
    try {
      chemical = await setHazardClasses(id, [...chemical.hazard_classes, ...suggestions]);
    } catch (failure) {
      error = failure.message;
    } finally {
      saving = false;
    }
  }
</script>

{#if error}
  <SheetHead sheet="۰۰۵" title="ماده" />
  <p class="alert" role="alert">{error}</p>
{:else if !chemical}
  <SheetHead sheet="۰۰۵" title="ماده" />
  <p class="muted">در حال بارگذاری…</p>
{:else}
  <SheetHead sheet="۰۰۵" title={chemical.name} />
  <nav class="crumbs" aria-label="مسیر">
    <a href={href.chemicals}>مواد</a> <span aria-hidden="true">/</span>
    <span aria-current="page">{chemical.name}</span>
  </nav>

  <section class="top">
    <div class="big-tile"><ElementTile {chemical} stock={stockText(totals)} size="lg" /></div>
    <div class="facts">
      <div class="title-row">
        <h1>{chemical.name}</h1>
        {#if canChange(user.role)}
          <a class="btn ghost" href={href.editChemical(chemical.id)}>ویرایش</a>
        {/if}
      </div>
      <dl>
        {#if chemical.formula}
          <dt>فرمول</dt>
          <dd class="strong"><Formula formula={chemical.formula} /></dd>
        {/if}
        {#if chemical.cas_number}
          <dt>شمارهٔ CAS</dt>
          <dd class="row">
            <bdi class="mono" dir="ltr">{chemical.cas_number}</bdi>
            <button class="icon" onclick={copyCas} aria-label="کپی شمارهٔ CAS">
              <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"
                ><rect x="8" y="8" width="12" height="12" rx="2" /><path
                  d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"
                /></svg
              >
            </button>
            {#if copied}<span class="muted small" role="status">کپی شد</span>{/if}
          </dd>
        {/if}
        <dt>گروه انبارش</dt>
        <dd class="row">
          <span class="swatch store-{group}" aria-hidden="true"></span>{STORAGE_GROUPS[group]}
        </dd>
        <dt>گروه خطر</dt>
        <dd class="row wrap">
          {#each chemical.hazard_classes as name (name)}
            <span class="badge">{HAZARD_LABELS[name] ?? name}</span>
          {:else}
            <span class="muted">ثبت نشده</span>
          {/each}
        </dd>
        {#if below !== null}
          <dt>حد سفارش</dt>
          <dd>
            {quantityText(chemical.reorder_level, chemical.reorder_unit)}
            <span class="small {below ? 'low' : 'enough'}"
              >· {below ? 'موجودی کمتر از حد سفارش است' : 'موجودی کافی است'}</span
            >
          </dd>
        {/if}
      </dl>
    </div>
  </section>

  <div class="panels">
    <Panel title="ایمنی (GHS)">
      {#snippet aside()}
        {#if ghs?.pubchem_url}از <a href={ghs.pubchem_url} target="_blank" rel="noreferrer"
            >PubChem</a
          >{/if}
      {/snippet}
      <div class="panel-body">
        {#if !chemical.cas_number}
          <p class="muted">برای دریافت دادهٔ ایمنی از PubChem، شمارهٔ CAS ماده را ثبت کنید.</p>
        {:else if ghsError}
          <p class="muted">{ghsError}</p>
        {:else if !ghs}
          <p class="muted">در حال دریافت از PubChem…</p>
        {:else if ghs.status !== 'classified'}
          <p class="muted">{GHS_STATUS[ghs.status]}</p>
        {:else}
          <div class="signal-row">
            <div class="pictograms">
              {#each ghs.pictograms as pictogram (pictogram.code)}
                <figure>
                  <GhsPictogram
                    code={pictogram.code}
                    label={GHS_LABELS[pictogram.code] ?? pictogram.name}
                  />
                  <figcaption>{GHS_LABELS[pictogram.code] ?? pictogram.name}</figcaption>
                </figure>
              {/each}
            </div>
            {#if ghs.signal_word}
              <span class="signal {ghs.signal_word === 'Danger' ? 'danger' : 'warning'}"
                >{ghs.signal_word === 'Danger' ? 'خطر' : 'هشدار'}</span
              >
            {/if}
          </div>
          <ul class="statements" dir="ltr">
            {#each ghs.hazard_statements as statement (statement.code)}
              <li><span class="mono code">{statement.code}</span>{statement.statement}</li>
            {/each}
          </ul>
        {/if}
        {#if ghs?.stale}
          <p class="muted small">PubChem در دسترس نبود؛ این اطلاعات از دریافت قبلی است.</p>
        {/if}
        {#if suggestions.length && canChange(user.role)}
          <div class="suggest">
            <span>پیشنهاد PubChem برای گروه خطر:</span>
            {#each suggestions as name (name)}<span class="badge">{HAZARD_LABELS[name]}</span
              >{/each}
            <button class="btn ghost" onclick={addSuggestions} disabled={saving}
              >افزودن به گروه‌های خطر</button
            >
          </div>
        {/if}
      </div>
    </Panel>

    <Panel title="بطری‌ها">
      {#snippet aside()}افزودن و ویرایش در قدم ۶{/snippet}
      {#if items.length}
        <div class="table-box">
          <table>
            <thead>
              <tr>
                <th scope="col">مکان</th>
                <th scope="col">مقدار</th>
                <th scope="col">انقضا</th>
                <th scope="col">وضعیت</th>
              </tr>
            </thead>
            <tbody>
              {#each items as item (item.id)}
                {@const status = expiryStatus(daysUntil(item.expiry_date))}
                <tr>
                  <td>{item.location || '—'}</td>
                  <td>{quantityText(item.quantity, item.unit)}</td>
                  <td>{faIsoDate(item.expiry_date) || '—'}</td>
                  <td><span class="chip {status.tone}">{status.label}</span></td>
                </tr>
              {/each}
            </tbody>
            <tfoot>
              <tr><td>جمع</td><td colspan="3">{stockText(totals)}</td></tr>
            </tfoot>
          </table>
        </div>
      {:else}
        <p class="panel-body muted">این ماده هنوز بطری ندارد.</p>
      {/if}
    </Panel>
  </div>
{/if}

<style>
  .crumbs {
    margin-block-end: 1rem;
    font-size: 0.9rem;
    color: var(--ink-3);
  }

  .top {
    display: flex;
    flex-wrap: wrap;
    gap: 1.75rem;
    align-items: flex-start;
    margin-block-end: 1.5rem;
  }

  .big-tile {
    flex: 0 0 196px;
  }

  .facts {
    flex: 1 1 360px;
    min-width: 0;
  }

  .title-row {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-start;
    gap: 0.75rem;
    margin-block-end: 0.75rem;
  }

  h1 {
    margin: 0;
    font-size: 2rem;
  }

  .title-row .btn {
    text-decoration: none;
  }

  dl {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: 0.5rem 1.25rem;
    margin: 0;
  }

  dt {
    color: var(--ink-2);
  }

  dd {
    margin: 0;
  }

  .strong {
    font-weight: 600;
  }

  .row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .wrap {
    flex-wrap: wrap;
  }

  .icon {
    display: inline-grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--card);
    cursor: pointer;
  }

  .icon :is(rect, path) {
    fill: none;
    stroke: var(--ink-2);
    stroke-width: 2;
  }

  .swatch {
    width: 14px;
    height: 14px;
    border: 1px solid var(--ink);
    border-radius: 2px;
  }

  .small {
    font-size: 0.82rem;
  }

  .low {
    color: var(--strontium);
  }

  .enough {
    color: var(--barium-ink);
  }

  .panels {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
    gap: 1.25rem;
    align-items: start;
  }

  .panel-body {
    margin: 0;
    padding: 1rem 1.25rem 1.25rem;
  }

  .signal-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 1rem;
    margin-block-end: 1rem;
  }

  .pictograms {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
  }

  figure {
    margin: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
  }

  figcaption {
    font-size: 0.75rem;
    color: var(--ink-2);
  }

  .signal {
    padding: 0.1rem 0.9rem;
    border-radius: 4px;
    font-weight: 800;
  }

  .signal.danger {
    background: var(--strontium);
    color: var(--card);
  }

  .signal.warning {
    background: var(--sodium);
    color: var(--ink);
  }

  .statements {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    font-size: 0.9rem;
  }

  .statements li {
    display: flex;
    gap: 0.6rem;
  }

  .code {
    min-width: 3rem;
    font-weight: 600;
  }

  .suggest {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
    margin-block-start: 1rem;
    padding-block-start: 1rem;
    border-block-start: 1px dashed var(--line);
    font-size: 0.9rem;
  }

  .table-box {
    overflow-x: auto;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
  }

  th,
  td {
    padding: 0.6rem 0.9rem;
    border-block-end: 1px solid var(--line);
    text-align: start;
  }

  thead th {
    background: var(--paper);
    color: var(--ink-2);
    font-size: 0.82rem;
    font-weight: 600;
  }

  tbody tr:last-child td {
    border-block-end: 0;
  }

  tfoot td {
    border-block-start: 1px solid var(--line);
    border-block-end: 0;
    font-weight: 700;
  }
</style>
