<script>
  // A formula with real subscripts: H2SO4 -> H₂SO₄ (formulaParts in format.js).
  import { formulaParts } from '../lib/format.js';

  let { formula } = $props();
  const parts = $derived(formulaParts(formula));
</script>

<bdi class="mono" dir="ltr"
  >{#each parts as part, index (index)}{#if part.sub}<sub>{part.text}</sub
      >{:else}{part.text}{/if}{/each}</bdi
>

<style>
  sub {
    font-size: 0.62em;
  }
</style>
