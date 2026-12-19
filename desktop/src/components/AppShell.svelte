<script>
  // The page frame after login: notebook divider tabs at the side, one per
  // part of the app, and the signed-in user. Later steps' parts are shown
  // dimmed with their step number.
  import { href } from '../lib/routes.js';
  import { roleLabel } from '../lib/format.js';
  import Logo from './Logo.svelte';

  let { user, section, onLogout, children } = $props();

  const TABS = [
    { key: 'workbench', label: 'میز کار', href: href.workbench, tone: 'copper' },
    { key: 'chemicals', label: 'مواد', href: href.chemicals, tone: 'potassium' },
  ];
  const LATER = [
    { label: 'انبارها', step: '۵', tone: 'copper' },
    { label: 'بطری‌ها', step: '۶', tone: 'barium' },
    { label: 'هشدارها', step: '۷', tone: 'sodium' },
    { label: 'کاربران', step: '۸', tone: 'ink-3' },
  ];
  const name = $derived(user.full_name || user.username);
</script>

<div class="frame">
  <nav aria-label="بخش‌های برنامه">
    <div class="brand"><Logo small /></div>
    <ul>
      {#each TABS as tab (tab.key)}
        <li>
          <a
            href={tab.href}
            class="tab"
            style:--tone="var(--{tab.tone})"
            aria-current={section === tab.key ? 'page' : undefined}>{tab.label}</a
          >
        </li>
      {/each}
      {#each LATER as tab (tab.label)}
        <li>
          <span class="tab later" style:--tone="var(--{tab.tone})" aria-disabled="true"
            >{tab.label} <small>قدم {tab.step}</small></span
          >
        </li>
      {/each}
    </ul>
    <div class="who">
      <span class="user"><span>{name}</span><span class="badge">{roleLabel(user.role)}</span></span>
      <button class="btn ghost" onclick={onLogout}>خروج</button>
    </div>
  </nav>
  <main class="content">{@render children()}</main>
</div>

<style>
  .frame {
    display: flex;
    flex-wrap: wrap;
    min-height: 100vh;
  }

  nav {
    flex: 1 1 176px;
    max-width: 210px;
    display: flex;
    flex-direction: column;
    gap: 1.4rem;
    padding-block: 1.5rem;
    border-inline-start: 1px solid var(--line);
    background: var(--paper-2);
  }

  .brand {
    padding-inline: 1.25rem;
  }

  ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
  }

  .tab {
    display: flex;
    align-items: center;
    justify-content: space-between;
    min-height: 44px;
    padding-inline: 1.1rem;
    border-inline-start: 6px solid var(--tone);
    color: var(--ink);
    text-decoration: none;
  }

  a.tab:hover {
    background: var(--card);
  }

  .tab[aria-current='page'] {
    margin-inline-end: -1px;
    border-block: 1px solid var(--line);
    border-inline-end: 1px solid var(--card);
    border-start-end-radius: var(--radius);
    border-end-end-radius: var(--radius);
    background: var(--card);
    font-weight: 700;
  }

  .later {
    border-inline-start-color: color-mix(in srgb, var(--tone) 35%, var(--paper-2));
    color: var(--ink-3);
  }

  .later small {
    font-size: 0.7rem;
  }

  .who {
    margin-block-start: auto;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    padding-inline: 1.25rem;
    font-size: 0.9rem;
  }

  .user {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-weight: 600;
  }

  .content {
    flex: 999 1 560px;
    min-width: 0;
    padding: 2rem 2.5rem 2.5rem;
  }

  @media (max-width: 700px) {
    nav {
      max-width: none;
    }

    .content {
      padding: 1.5rem 1rem;
    }
  }
</style>
