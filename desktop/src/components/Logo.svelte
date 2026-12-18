<script>
  // The caesium tile of the periodic table: Cs = ChemStock.
  let { small = false } = $props();
</script>

<div class="logo" class:small role="img" aria-label="ChemStock">
  <span class="top"><span>55</span><span>132.91</span></span>
  <span class="sym">Cs</span>
  <span class="name">ChemStock</span>
</div>

<style>
  .logo {
    direction: ltr;
    display: grid;
    grid-template-rows: auto 1fr auto;
    flex: none;
    width: 64px;
    height: 72px;
    padding: 5px 6px 0;
    overflow: hidden;
    border: 2px solid var(--ink);
    border-radius: 4px;
    background: var(--card);
    color: var(--ink);
  }

  .top {
    display: flex;
    justify-content: space-between;
    font-family: var(--font-mono);
    font-size: 9px;
    line-height: 1;
  }

  .sym {
    align-self: center;
    justify-self: center;
    font-size: 28px;
    font-weight: 800;
    line-height: 1;
  }

  .name {
    margin-inline: -6px;
    padding: 2px 0 3px;
    background: var(--copper);
    color: var(--on-copper);
    font-family: var(--font-mono);
    font-size: 7.5px;
    text-align: center;
  }

  .small {
    width: 40px;
    height: 44px;
    padding: 3px 4px 0;
  }

  .small .top {
    display: none;
  }

  .small .sym {
    font-size: 18px;
  }

  .small .name {
    margin-inline: -4px;
    height: 6px;
    padding: 0;
    font-size: 0;
  }
</style>
