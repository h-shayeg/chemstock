<script>
  import { onMount } from 'svelte';
  import AppShell from './components/AppShell.svelte';
  import ChemicalDetail from './components/ChemicalDetail.svelte';
  import ChemicalForm from './components/ChemicalForm.svelte';
  import Chemicals from './components/Chemicals.svelte';
  import Login from './components/Login.svelte';
  import Splash from './components/Splash.svelte';
  import UpdateDialog from './components/UpdateDialog.svelte';
  import Workbench from './components/Workbench.svelte';
  import { currentUser, logout } from './lib/api.js';
  import { checkUpdate, isDesktop, watchStartup } from './lib/desktop.js';
  import { parseRoute } from './lib/routes.js';

  let user = $state(null);
  let ready = $state(false);
  // In the Windows app the server starts with the window: wait for it.
  let startup = $state(isDesktop ? null : { stages: [], ready: true, failed: false });
  let update = $state(null);
  let route = $state(parseRoute(location.hash));
  let started = false;
  let updateChecked = false;

  const section = $derived(route.name === 'workbench' ? 'workbench' : 'chemicals');

  async function begin() {
    started = true;
    try {
      user = await currentUser();
    } catch {
      user = null;
    }
    ready = true;
  }

  onMount(() => {
    const follow = () => (route = parseRoute(location.hash));
    window.addEventListener('hashchange', follow);
    let stop;
    if (isDesktop) {
      watchStartup((state) => {
        startup = state;
        if (state.ready && !started) begin();
      }).then((unlisten) => (stop = unlisten));
    } else {
      begin();
    }
    return () => {
      window.removeEventListener('hashchange', follow);
      stop?.();
    };
  });

  // Once someone is logged in, look for a newer version (Windows app only).
  $effect(() => {
    if (isDesktop && user && !updateChecked) {
      updateChecked = true;
      checkUpdate().then((found) => (update = found));
    }
  });

  function signOut() {
    logout();
    user = null;
  }
</script>

{#if !startup?.ready}
  <Splash {startup} />
{:else if ready}
  {#if user}
    <AppShell {user} {section} onLogout={signOut}>
      {#key route}
        {#if route.name === 'chemicals'}
          <Chemicals {user} />
        {:else if route.name === 'chemical'}
          <ChemicalDetail id={route.id} {user} />
        {:else if route.name === 'chemical-new'}
          <ChemicalForm />
        {:else if route.name === 'chemical-edit'}
          <ChemicalForm id={route.id} />
        {:else}
          <Workbench {user} />
        {/if}
      {/key}
    </AppShell>
    {#if update}
      <UpdateDialog info={update} onClose={() => (update = null)} />
    {/if}
  {:else}
    <Login onLoggedIn={(loggedIn) => (user = loggedIn)} />
  {/if}
{/if}
