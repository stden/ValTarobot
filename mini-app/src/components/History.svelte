<script>
  import { onMount } from 'svelte';
  
  export let user;
  export let onBack;
  
  let loading = true;
  let error = null;
  let readings = [];
  let currentReading = null;
  let viewingDetails = false;
  
  // Загрузка истории раскладов
  onMount(async () => {
    try {
      loading = true;
      // Получение истории с сервера
      const response = await fetch('/api/tarot/history', {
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
        error = data.error;
      } else {
        readings = data.readings || [];
      }
    } catch (err) {
      console.error('Ошибка при получении истории:', err);
      error = 'Не удалось загрузить историю раскладов. Попробуйте позже.';
    } finally {
      loading = false;
    }
  });
  
  // Форматирование даты и времени
  function formatDateTime(dateString) {
    if (!dateString) return 'Неизвестно';
    
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('ru-RU', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    }).format(date);
  }
  
  // Форматирование типа расклада
  function formatLayoutType(type) {
    switch (type) {
      case 'single':
        return 'Карта дня';
      case 'three':
        return 'Расклад из трех карт';
      case 'celtic':
        return 'Кельтский крест';
      default:
        return type;
    }
  }
  
  // Просмотр деталей расклада
  function viewReadingDetails(reading) {
    currentReading = reading;
    viewingDetails = true;
  }
  
  // Возврат к списку
  function backToList() {
    viewingDetails = false;
    currentReading = null;
  }
</script>

<div class="history">
  <h2 class="mb-4 text-center fw-bold">История раскладов</h2>
  
  {#if loading}
    <div class="d-flex justify-content-center my-5">
      <div class="spinner-border text-primary" role="status">
        <span class="visually-hidden">Загрузка...</span>
      </div>
    </div>
  {:else if error}
    <div class="alert alert-danger" role="alert">
      <p class="mb-0">{error}</p>
    </div>
    <div class="text-center mt-4">
      <button class="btn btn-outline-secondary" on:click={onBack}>
        Вернуться к выбору
      </button>
    </div>
  {:else if viewingDetails && currentReading}
    <div class="card border-0 shadow mb-4">
      <div class="card-header bg-dark bg-opacity-25 py-3">
        <div class="d-flex justify-content-between align-items-center">
          <h5 class="card-title mb-0">{formatLayoutType(currentReading.layout_type)}</h5>
          <button class="btn btn-sm btn-outline-secondary" on:click={backToList}>
            Назад к списку
          </button>
        </div>
      </div>
      <div class="card-body p-4">
        <p class="text-muted mb-3">
          <small>{formatDateTime(currentReading.timestamp)}</small>
        </p>
        
        {#if currentReading.question}
          <div class="mb-4">
            <h6 class="mb-2">Вопрос:</h6>
            <p class="mb-0 fst-italic">"{currentReading.question}"</p>
          </div>
        {/if}
        
        <div class="mb-4">
          <h6 class="mb-3">Карты в раскладе:</h6>
          <div class="row row-cols-1 row-cols-md-2 g-3">
            {#each currentReading.cards as card}
              <div class="col">
                <div class="card h-100 bg-dark bg-opacity-10 border-0">
                  <div class="card-body">
                    <div class="d-flex align-items-center">
                      <div class="me-3">
                        <div class="placeholder-card-mini {card.includes('перевернута') ? 'reversed' : ''}">
                          <span>{card.charAt(0)}</span>
                        </div>
                      </div>
                      <div>
                        <p class="mb-0">{card}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            {/each}
          </div>
        </div>
        
        {#if currentReading.interpretation}
          <div class="interpretation-section">
            <h6 class="mb-2">Интерпретация:</h6>
            <p class="mb-0">{currentReading.interpretation}</p>
          </div>
        {/if}
      </div>
    </div>
    
    <div class="text-center mt-3">
      <button class="btn btn-outline-secondary" on:click={backToList}>
        Вернуться к списку
      </button>
    </div>
  {:else if readings.length === 0}
    <div class="card border-0 shadow mb-4">
      <div class="card-body p-4 text-center">
        <p class="mb-3">У вас пока нет выполненных раскладов.</p>
        <p class="mb-0">Вернитесь на главную страницу и выполните свой первый расклад!</p>
      </div>
    </div>
    
    <div class="text-center mt-4">
      <button class="btn btn-outline-secondary" on:click={onBack}>
        Вернуться к выбору
      </button>
    </div>
  {:else}
    <div class="card border-0 shadow mb-4">
      <div class="card-body p-4">
        <h5 class="mb-4">Ваши последние расклады</h5>
        
        <div class="readings-list">
          {#each readings as reading, index}
            <div class="reading-item {index < readings.length - 1 ? 'mb-3 pb-3 border-bottom' : ''}">
              <div class="d-flex justify-content-between align-items-start">
                <div>
                  <h6 class="mb-1">{formatLayoutType(reading.layout_type)}</h6>
                  <p class="mb-2 text-muted small">{formatDateTime(reading.timestamp)}</p>
                  
                  {#if reading.question}
                    <p class="mb-2 small text-truncate" style="max-width: 200px;">
                      <strong>Вопрос:</strong> {reading.question}
                    </p>
                  {/if}
                  
                  <div class="cards-preview">
                    <small class="text-muted">
                      Карты: {reading.cards.length > 0 ? reading.cards.join(', ') : 'Нет данных'}
                    </small>
                  </div>
                </div>
                
                <button class="btn btn-sm btn-outline-primary" on:click={() => viewReadingDetails(reading)}>
                  Подробнее
                </button>
              </div>
            </div>
          {/each}
        </div>
      </div>
    </div>
    
    <div class="text-center mt-4">
      <button class="btn btn-outline-secondary" on:click={onBack}>
        Вернуться к выбору
      </button>
    </div>
  {/if}
</div>

<style>
  .reading-item:hover {
    background-color: rgba(0, 0, 0, 0.03);
  }
  
  .placeholder-card-mini {
    width: 30px;
    height: 45px;
    background: linear-gradient(135deg, #2c3e50, #4a6572);
    border-radius: 5px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-weight: bold;
    transition: transform 0.3s ease;
  }
  
  .placeholder-card-mini.reversed {
    transform: rotate(180deg);
  }
  
  .cards-preview {
    max-width: 250px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
</style>