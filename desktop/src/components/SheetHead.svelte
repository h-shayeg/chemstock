<script>
  // Every screen opens like a lab notebook entry: sheet number and date.
  import { faDate } from '../lib/format.js';

  let { sheet, title } = $props();
  const today = faDate(new Date());
</script>

<div class="sheet-head"><span>برگه‌ی {sheet} · {title}</span><span>{today}</span></div>
