<script>
  // A white card with a heading bar; aside is a snippet shown at the far end.
  let { title, aside, children } = $props();
</script>

<section class="panel">
  <div class="panel-head">
    <h2>{title}</h2>
    {#if aside}<span class="aside">{@render aside()}</span>{/if}
  </div>
  {@render children()}
</section>

<style>
  .panel {
    min-width: 0;
    border: 1px solid var(--line);
    border-radius: var(--radius);
    background: var(--card);
  }

  .panel-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.75rem;
    padding: 0.85rem 1.25rem;
    border-block-end: 1px solid var(--line);
  }

  h2 {
    margin: 0;
    font-size: 1.05rem;
  }

  .aside {
    font-size: 0.82rem;
    color: var(--ink-2);
  }
</style>
