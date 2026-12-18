<script>
  import { onMount } from 'svelte';
  import Home from './components/Home.svelte';
  import Login from './components/Login.svelte';
  import { currentUser, logout } from './lib/api.js';

  let user = $state(null);
  let ready = $state(false);

  onMount(async () => {
    try {
      user = await currentUser();
    } catch {
      user = null;
    }
    ready = true;
  });

  function signOut() {
    logout();
    user = null;
  }
</script>

{#if ready}
  {#if user}
    <Home {user} onLogout={signOut} />
  {:else}
    <Login onLoggedIn={(loggedIn) => (user = loggedIn)} />
  {/if}
{/if}
