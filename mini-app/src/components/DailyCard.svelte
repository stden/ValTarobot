<script>
  import { onMount } from 'svelte';
  
  export let user;
  export let onBack;
  
  let loading = true;
  let error = null;
  let card = null;
  let interpretation = '';
  let isReversed = false;
  
  // Загрузка карты дня
  onMount(async () => {
    try {
      loading = true;
      // Получение карты дня с сервера
      const response = await fetch('/api/tarot/daily', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          telegram_id: user?.id
        })
      });
      
      if (!response.ok) {
        throw new Error(`Ошибка HTTP: ${response.status}`);
      }
      
      const data = await response.json();
      
      if (data.error) {
        if (data.error === 'daily_unavailable') {
          error = 'Вы уже получили карту дня сегодня. Возвращайтесь завтра!';
        } else {
          error = data.error;
        }
      } else {
        card = data.card;
        isReversed = data.is_reversed;
        interpretation = data.interpretation || '';
      }
    } catch (err) {
      console.error('Ошибка при получении карты дня:', err);
      error = 'Не удалось получить карту дня. Попробуйте позже.';
    } finally {
      loading = false;
    }
  });
  
  // Форматирование даты
  function formatDate(date) {
    return new Intl.DateTimeFormat('ru-RU', {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    }).format(new Date(date));
  }
</script>

<div class="daily-card">
  <h2 class="mb-4 text-center fw-bold">Карта дня</h2>
  
  {#if loading}
    <div class="d-flex justify-content-center my-5">
      <div class="spinner-border text-primary" role="status">
        <span class="visually-hidden">Загрузка...</span>
      </div>
    </div>
  {:else if error}
    <div class="alert alert-info text-center" role="alert">
      <p class="mb-0">{error}</p>
    </div>
    <div class="text-center mt-4">
      <button class="btn btn-outline-secondary" on:click={onBack}>
        Вернуться к выбору
      </button>
    </div>
  {:else if card}
    <div class="card mb-4 border-0 shadow">
      <div class="card-header bg-dark bg-opacity-25 text-center py-3">
        <h3 class="card-title mb-0">{formatDate(new Date())}</h3>
      </div>
      <div class="card-body p-4">
        <div class="row">
          <div class="col-md-4 mb-4 mb-md-0">
            <div class="card-image-container text-center">
              {#if card.image_url}
                <div class="mb-3 position-relative">
                  <img 
                    src={card.image_url} 
                    alt={card.name} 
                    class="img-fluid tarot-card rounded shadow {isReversed ? 'reversed' : ''}"
                  />
                  {#if isReversed}
                    <span class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-warning text-dark">
                      Перевернута
                    </span>
                  {/if}
                </div>
              {:else}
                <div class="placeholder-card {isReversed ? 'reversed' : ''}">
                  <div class="card-placeholder-content">
                    <p class="fs-4 mb-0">{card.name}</p>
                    <p class="text-muted">{isReversed ? 'Перевернута' : 'Прямое положение'}</p>
                  </div>
                </div>
              {/if}
              <h4 class="mt-3 mb-1">{card.name}</h4>
              <p class="text-muted small">{isReversed ? 'Перевернутое положение' : 'Прямое положение'}</p>
            </div>
          </div>
          <div class="col-md-8">
            <div class="card-meaning">
              <h5 class="text-primary mb-3">Значение:</h5>
              <p class="mb-4">{isReversed ? card.reversed_meaning : card.upright_meaning}</p>
              
              <h5 class="text-primary mb-3">Интерпретация для вас:</h5>
              <p class="mb-0">{interpretation || 'Интерпретация недоступна.'}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <div class="text-center mt-4">
      <button class="btn btn-primary me-2" on:click={() => window.Telegram?.WebApp?.close()}>
        Поделиться в чате
      </button>
      <button class="btn btn-outline-secondary" on:click={onBack}>
        Вернуться к выбору
      </button>
    </div>
  {/if}
</div>

<style>
  .tarot-card {
    max-width: 100%;
    height: auto;
    transition: transform 0.5s ease;
    box-shadow: 0 5px 15px rgba(0, 0, 0, 0.3);
  }
  
  .tarot-card.reversed {
    transform: rotate(180deg);
  }
  
  .placeholder-card {
    width: 100%;
    aspect-ratio: 3/5;
    background: linear-gradient(135deg, #2c3e50, #4a6572);
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    text-align: center;
    transition: transform 0.5s ease;
    box-shadow: 0 5px 15px rgba(0, 0, 0, 0.3);
  }
  
  .placeholder-card.reversed {
    transform: rotate(180deg);
  }
  
  .card-placeholder-content {
    padding: 1rem;
  }
</style>