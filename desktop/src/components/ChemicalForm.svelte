<script>
  // Add or edit a chemical (approved design, step 4). The tile beside the form
  // follows what is typed. Hazard classes are saved with their own call.
  import { onMount } from 'svelte';
  import {
    createChemical,
    deleteChemical,
    getChemical,
    setHazardClasses,
    updateChemical,
  } from '../lib/api.js';
  import {
    HAZARD_CLASSES,
    HAZARD_LABELS,
    STORAGE_GROUPS,
    UNIT_LABELS,
    isValidCas,
    storageGroup,
  } from '../lib/chemicals.js';
  import { toLatinDigits } from '../lib/format.js';
  import { href } from '../lib/routes.js';
  import ElementTile from './ElementTile.svelte';
  import SheetHead from './SheetHead.svelte';

  let { id = null } = $props();

  let name = $state('');
  let formula = $state('');
  let cas = $state('');
  let hazardClasses = $state([]);
  let reorder = $state('');
  let unit = $state('');
  let savedClasses = [];
  let loading = $state(true);
  let saving = $state(false);
  let error = $state('');
  let confirmingDelete = $state(false);

  const editing = $derived(Boolean(id));
  const casState = $derived(!cas.trim() ? 'empty' : isValidCas(cas) ? 'ok' : 'bad');
  const reorderValue = $derived(toLatinDigits(reorder).trim());
  const reorderProblem = $derived(
    reorderValue && !(Number(reorderValue) >= 0)
      ? 'حد سفارش باید یک عدد باشد.'
      : Boolean(reorderValue) !== Boolean(unit)
        ? 'حد سفارش و واحد را با هم پر کنید، یا هر دو را خالی بگذارید.'
        : '',
  );
  const preview = $derived({
    name: name.trim() || 'نام ماده',
    formula,
    cas_number: cas.trim(),
    hazard_classes: hazardClasses,
  });

  onMount(async () => {
    if (!id) {
      loading = false;
      return;
    }
    try {
      const chemical = await getChemical(id);
      name = chemical.name;
      formula = chemical.formula ?? '';
      cas = chemical.cas_number ?? '';
      hazardClasses = [...chemical.hazard_classes];
      savedClasses = [...chemical.hazard_classes];
      reorder = chemical.reorder_level == null ? '' : String(Number(chemical.reorder_level));
      unit = chemical.reorder_unit ?? '';
    } catch (failure) {
      error = failure.message;
    } finally {
      loading = false;
    }
  });

  const sameClasses = (a, b) => a.length === b.length && a.every((name) => b.includes(name));

  async function save(event) {
    event.preventDefault();
    error = '';
    if (!name.trim()) return (error = 'نام ماده لازم است.');
    if (casState === 'bad') return (error = 'شمارهٔ CAS درست نیست؛ رقم کنترل آن را بررسی کنید.');
    if (reorderProblem) return (error = reorderProblem);
    const data = {
      name: name.trim(),
      formula: formula.trim() || null,
      cas_number: cas.trim() || null,
      reorder_level: reorderValue || null,
      reorder_unit: reorderValue ? unit : null,
    };
    saving = true;
    try {
      const saved = editing ? await updateChemical(id, data) : await createChemical(data);
      if (!sameClasses(hazardClasses, editing ? savedClasses : [])) {
        await setHazardClasses(saved.id, hazardClasses);
      }
      location.hash = href.chemical(saved.id);
    } catch (failure) {
      error =
        failure.status === 409 ? 'مادهٔ دیگری با همین شمارهٔ CAS ثبت شده است.' : failure.message;
    } finally {
      saving = false;
    }
  }

  async function remove() {
    saving = true;
    try {
      await deleteChemical(id);
      location.hash = href.chemicals;
    } catch (failure) {
      error =
        failure.status === 409
          ? 'این ماده بطری دارد و حذف نمی‌شود. اول بطری‌هایش را بردارید.'
          : failure.message;
      confirmingDelete = false;
    } finally {
      saving = false;
    }
  }
</script>

<SheetHead sheet="۰۰۶" title={editing ? 'ویرایش ماده' : 'مادهٔ تازه'} />
<nav class="crumbs" aria-label="مسیر">
  <a href={href.chemicals}>مواد</a> <span aria-hidden="true">/</span>
  {#if editing}<a href={href.chemical(id)}>{name}</a> <span aria-hidden="true">/</span>{/if}
  <span aria-current="page">{editing ? 'ویرایش' : 'افزودن ماده'}</span>
</nav>
<h1>{editing ? 'ویرایش ماده' : 'افزودن ماده'}</h1>

{#if loading}
  <p class="muted">در حال بارگذاری…</p>
{:else}
  <div class="layout">
    <form class="card" onsubmit={save} novalidate>
      <div class="card-head"><span>کارت ماده</span><span>* لازم</span></div>
      <div class="body">
        {#if error}<p class="alert" role="alert">{error}</p>{/if}

        <div class="field">
          <label for="chemical-name">نام ماده *</label>
          <input id="chemical-name" class="input" bind:value={name} required maxlength="255" />
        </div>

        <div class="pair">
          <div class="field">
            <label for="chemical-formula">فرمول</label>
            <input
              id="chemical-formula"
              class="input mono"
              dir="ltr"
              bind:value={formula}
              maxlength="100"
            />
            <span class="hint">عددها خودکار زیرنویس می‌شوند.</span>
          </div>
          <div class="field">
            <label for="chemical-cas">شمارهٔ CAS</label>
            <input
              id="chemical-cas"
              class="input mono {casState}"
              dir="ltr"
              bind:value={cas}
              maxlength="12"
              placeholder="7664-93-9"
              aria-describedby="cas-state"
            />
            <span id="cas-state" class="hint {casState}" aria-live="polite">
              {#if casState === 'ok'}رقم کنترل درست است{:else if casState === 'bad'}شمارهٔ CAS درست
                نیست{:else}اختیاری؛ برای دریافت دادهٔ ایمنی از PubChem لازم است{/if}
            </span>
          </div>
        </div>

        <fieldset>
          <legend>گروه خطر</legend>
          <div class="chips">
            {#each HAZARD_CLASSES as key (key)}
              <label class="hazard" class:on={hazardClasses.includes(key)}>
                <input type="checkbox" value={key} bind:group={hazardClasses} />
                {HAZARD_LABELS[key]}
              </label>
            {/each}
          </div>
          <span class="hint">
            بعد از ذخیره، PubChem با شمارهٔ CAS گروه‌های پیشنهادی را می‌دهد و در صفحهٔ ماده می‌توانید
            تأییدشان کنید.
          </span>
        </fieldset>

        <div class="pair">
          <div class="field">
            <label for="chemical-reorder">حد سفارش</label>
            <input id="chemical-reorder" class="input" inputmode="decimal" bind:value={reorder} />
          </div>
          <div class="field">
            <label for="chemical-unit">واحد</label>
            <select id="chemical-unit" class="input" bind:value={unit}>
              <option value="">—</option>
              {#each Object.entries(UNIT_LABELS) as [code, label] (code)}
                <option value={code}>{label} ({code})</option>
              {/each}
            </select>
          </div>
        </div>
        <span class="hint below-pair">
          اگر موجودی از این کمتر شود، در هشدارهای «کمبود» می‌آید. خالی بماند یعنی بدون هشدار.
        </span>

        <div class="actions">
          <button class="btn primary" type="submit" disabled={saving}>ذخیره</button>
          <a class="btn ghost" href={editing ? href.chemical(id) : href.chemicals}>انصراف</a>
          {#if editing}
            <span class="spacer"></span>
            {#if confirmingDelete}
              <span class="confirm" role="alert">این ماده برای همیشه حذف شود؟</span>
              <button class="btn danger" type="button" onclick={remove} disabled={saving}
                >بله، حذف شود</button
              >
              <button class="btn ghost" type="button" onclick={() => (confirmingDelete = false)}
                >نه</button
              >
            {:else}
              <button
                class="btn ghost delete"
                type="button"
                onclick={() => (confirmingDelete = true)}>حذف ماده</button
              >
            {/if}
          {/if}
        </div>
      </div>
    </form>

    <aside>
      <h2>پیش‌نمایش کاشی</h2>
      <ElementTile chemical={preview} stock={editing ? '' : 'هنوز بطری ندارد'} size="lg" />
      <p class="muted small">
        گروه انبارش از گروه خطر به‌دست می‌آید: <strong
          >{STORAGE_GROUPS[storageGroup(hazardClasses)]}</strong
        >.
      </p>
    </aside>
  </div>
{/if}

<style>
  .crumbs {
    margin-block-end: 1rem;
    font-size: 0.9rem;
    color: var(--ink-3);
  }

  h1 {
    margin: 0 0 1.25rem;
    font-size: 1.85rem;
  }

  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: 1.75rem;
    align-items: flex-start;
  }

  .card {
    flex: 1 1 480px;
    min-width: 0;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--card);
  }

  .body {
    padding: 1.4rem 1.5rem 1.5rem;
  }

  .pair {
    display: flex;
    flex-wrap: wrap;
    gap: 0 1rem;
  }

  .pair .field {
    flex: 1 1 200px;
  }

  .hint {
    font-size: 0.78rem;
    color: var(--ink-2);
  }

  .hint.ok {
    color: var(--barium-ink);
  }

  .hint.bad {
    color: var(--strontium);
  }

  .input.ok {
    border-color: var(--barium);
  }

  .input.bad {
    border-color: var(--strontium);
  }

  .below-pair {
    display: block;
    margin-block: -0.6rem 1.1rem;
  }

  fieldset {
    margin: 0 0 1.1rem;
    padding: 0;
    border: 0;
  }

  legend {
    margin-block-end: 0.5rem;
    padding: 0;
    font-size: 0.92rem;
    font-weight: 600;
  }

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-block-end: 0.4rem;
  }

  .hazard {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    min-height: 36px;
    padding-inline: 0.75rem;
    border: 1px solid var(--line);
    border-radius: 4px;
    background: var(--card);
    font-size: 0.88rem;
    cursor: pointer;
  }

  .hazard.on {
    border-color: var(--copper);
    background: var(--copper-wash);
  }

  .hazard input {
    width: 16px;
    height: 16px;
    margin: 0;
    accent-color: var(--copper);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem;
    padding-block-start: 1rem;
    border-block-start: 1px dashed var(--line);
  }

  .actions a.btn {
    text-decoration: none;
  }

  .spacer {
    flex: 1;
  }

  .delete {
    color: var(--strontium);
  }

  .btn.danger {
    border: 0;
    background: var(--strontium);
    color: var(--card);
  }

  .confirm {
    font-size: 0.88rem;
    color: var(--strontium);
  }

  aside {
    flex: 0 1 280px;
    display: flex;
    flex-direction: column;
    gap: 0.9rem;
  }

  aside h2 {
    margin: 0;
    font-size: 0.95rem;
  }

  .small {
    margin: 0;
    font-size: 0.82rem;
  }
</style>
