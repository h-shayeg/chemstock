<script>
  import { onMount } from 'svelte';
  import Home from './components/Home.svelte';
  import Login from './components/Login.svelte';
  import Splash from './components/Splash.svelte';
  import UpdateDialog from './components/UpdateDialog.svelte';
  import { currentUser, logout } from './lib/api.js';
  import { checkUpdate, isDesktop, watchStartup } from './lib/desktop.js';

  let user = $state(null);
  let ready = $state(false);
  // In the Windows app the server starts with the window: wait for it.
  let startup = $state(isDesktop ? null : { stages: [], ready: true, failed: false });
  let update = $state(null);
  let started = false;
  let updateChecked = false;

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
    if (!isDesktop) {
      begin();
      return;
    }
    let stop;
    watchStartup((state) => {
      startup = state;
      if (state.ready && !started) begin();
    }).then((unlisten) => (stop = unlisten));
    return () => stop?.();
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
    <Home {user} onLogout={signOut} />
    {#if update}
      <UpdateDialog info={update} onClose={() => (update = null)} />
    {/if}
  {:else}
    <Login onLoggedIn={(loggedIn) => (user = loggedIn)} />
  {/if}
{/if}
