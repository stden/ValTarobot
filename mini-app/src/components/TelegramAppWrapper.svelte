<script>
  import { onMount } from 'svelte';

  // Проверка окружения Telegram WebApp
  let isTelegramWebApp = false;

  onMount(() => {
    isTelegramWebApp = window.Telegram && window.Telegram.WebApp;
  });
</script>

<div class="telegram-app-wrapper" class:telegram-env={isTelegramWebApp}>
  <slot></slot>
</div>

<style>
  .telegram-app-wrapper {
    min-height: 100vh;
    width: 100%;
    padding-bottom: 2rem;
  }
  
  .telegram-env {
    /* Специфичные стили для окружения Telegram */
    min-height: calc(100vh - 20px);
    padding-bottom: 0;
  }
</style>