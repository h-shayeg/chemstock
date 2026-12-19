<script>
  // A chemical as a tile of the periodic table: the CAS number in the corner
  // (like an atomic number), the formula with real subscripts, the name and
  // the stock. The stripe on the edge is the storage group's colour.
  import { storageGroup } from '../lib/chemicals.js';
  import Formula from './Formula.svelte';

  // flag: {tone: "low" | "soon" | "expired", label}; size: "sm" | "md" | "lg"
  let { chemical, stock = '', flag = null, size = 'md', href = null } = $props();

  const group = $derived(storageGroup(chemical.hazard_classes));
</script>

<svelte:element this={href ? 'a' : 'div'} {href} class="tile {size}" class:lift={href}>
  <span class="stripe store-{group}" aria-hidden="true"></span>
  {#if flag}<span class="flag {flag.tone}">{flag.label}</span>{/if}
  <span class="cas mono" dir="ltr">{chemical.cas_number ?? ''}</span>
  <span class="formula"><Formula formula={chemical.formula} /></span>
  <span class="name">{chemical.name}</span>
  {#if stock}<span class="stock">{stock}</span>{/if}
</svelte:element>

<style>
  .tile {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    min-height: 148px;
    padding: 0.5rem 1.3rem 0.65rem 0.75rem;
    overflow: hidden;
    border: 1.5px solid var(--ink);
    border-radius: var(--radius);
    background: var(--card);
    color: var(--ink);
    text-decoration: none;
  }

  .stripe {
    position: absolute;
    inset-block: 0;
    inset-inline-start: 0;
    width: 8px;
    border-inline-end: 1px solid var(--ink);
  }

  .cas {
    align-self: flex-end;
    min-height: 1.2em;
    font-size: 0.75rem;
    color: var(--ink-2);
  }

  .formula {
    align-self: center;
    font-size: 1.55rem;
    font-weight: 600;
    line-height: 1.5;
  }

  .name {
    font-weight: 700;
    text-align: center;
    line-height: 1.5;
  }

  .stock {
    margin-block-start: auto;
    font-size: 0.75rem;
    text-align: center;
    color: var(--ink-2);
  }

  .flag {
    position: absolute;
    inset-block-start: 0.5rem;
    inset-inline-start: 1rem;
    padding: 0 0.4rem;
    border-radius: 4px;
    font-size: 0.7rem;
    font-weight: 700;
  }

  .flag.low,
  .flag.expired {
    background: var(--strontium-wash);
    color: var(--strontium);
  }

  .flag.soon {
    background: var(--sodium-wash);
    color: var(--sodium-ink);
  }

  .sm {
    min-height: 120px;
  }

  .sm .formula {
    font-size: 1.35rem;
  }

  .lg {
    min-height: 220px;
    padding: 0.75rem 1.6rem 1rem 1rem;
    border-width: 2px;
  }

  .lg .stripe {
    width: 11px;
  }

  .lg .cas {
    font-size: 0.88rem;
  }

  .lg .formula {
    margin-block-start: 1rem;
    font-size: 2.3rem;
  }

  .lg .name {
    font-size: 1.05rem;
  }

  .lg .stock {
    font-size: 0.82rem;
  }
</style>
