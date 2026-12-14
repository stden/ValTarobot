<script>
  import { onMount } from 'svelte';
  import TelegramAppWrapper from './components/TelegramAppWrapper.svelte';
  import TarotReadingSelection from './components/TarotReadingSelection.svelte';
  import DailyCard from './components/DailyCard.svelte';
  import ThreeCardSpread from './components/ThreeCardSpread.svelte';
  import CelticCross from './components/CelticCross.svelte';
  import UserProfile from './components/UserProfile.svelte';
  import History from './components/History.svelte';
  
  let currentView = 'selection';
  let telegramUser = null;
  let isInitialized = false;
  
  // Инициализация Telegram Mini App
  onMount(() => {
    try {
      // Получаем данные пользователя из Telegram
      if (window.Telegram && window.Telegram.WebApp) {
        const webApp = window.Telegram.WebApp;
        webApp.ready();
        webApp.expand();
        
        telegramUser = webApp.initDataUnsafe?.user || {};
        isInitialized = true;
        
        // Устанавливаем основной цвет для кнопки "Назад"
        webApp.setBackgroundColor(webApp.themeParams.bg_color || '#1e1e1e');
        webApp.setHeaderColor('secondary_bg_color');
        
        // Устанавливаем обработчик событий на кнопку "Назад"
        webApp.BackButton.onClick(() => {
          if (currentView !== 'selection') {
            currentView = 'selection';
            webApp.BackButton.hide();
          }
        });
      } else {
        console.error('Telegram WebApp не найден!');
      }
    } catch (error) {
      console.error('Ошибка инициализации Telegram WebApp:', error);
    }
  });
  
  function handleSelectReading(reading) {
    currentView = reading;
    if (window.Telegram && window.Telegram.WebApp) {
      window.Telegram.WebApp.BackButton.show();
    }
  }
  
  function handleBack() {
    currentView = 'selection';
    if (window.Telegram && window.Telegram.WebApp) {
      window.Telegram.WebApp.BackButton.hide();
    }
  }
</script>

<TelegramAppWrapper>
  <div class="container py-4">
    {#if !isInitialized}
      <div class="d-flex justify-content-center align-items-center" style="height: 80vh;">
        <div class="spinner-border text-primary" role="status">
          <span class="visually-hidden">Загрузка...</span>
        </div>
      </div>
    {:else if currentView === 'selection'}
      <TarotReadingSelection onSelect={handleSelectReading} />
    {:else if currentView === 'daily'}
      <DailyCard user={telegramUser} onBack={handleBack} />
    {:else if currentView === 'three-card'}
      <ThreeCardSpread user={telegramUser} onBack={handleBack} />
    {:else if currentView === 'celtic-cross'}
      <CelticCross user={telegramUser} onBack={handleBack} />
    {:else if currentView === 'profile'}
      <UserProfile user={telegramUser} onBack={handleBack} />
    {:else if currentView === 'history'}
      <History user={telegramUser} onBack={handleBack} />
    {/if}
  </div>
</TelegramAppWrapper>

<style>
  :global(body) {
    background-color: var(--bs-dark);
    color: var(--bs-light);
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen-Sans, Ubuntu, Cantarell, 'Helvetica Neue', sans-serif;
  }
  
  :global(.mini-app-card) {
    border-radius: 10px;
    transition: all 0.3s ease;
    cursor: pointer;
  }
  
  :global(.mini-app-card:hover) {
    transform: translateY(-5px);
    box-shadow: 0 10px 20px rgba(0, 0, 0, 0.2);
  }
</style>