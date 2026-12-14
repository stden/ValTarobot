<script>
  import { onMount } from 'svelte';
  
  export let user;
  export let onBack;
  
  // Состояния компонента
  let step = 'question'; // question, loading, result
  let question = '';
  let loading = false;
  let error = null;
  let cards = [];
  let interpretation = '';
  
  // Позиции карт в раскладе "Кельтский крест"
  const positions = [
    { id: 'current', name: 'Текущая ситуация', description: 'Настоящее положение дел' },
    { id: 'cross', name: 'Преграда', description: 'Противодействующие силы или препятствия' },
    { id: 'below', name: 'Основание', description: 'Прошлые события, фундамент ситуации' },
    { id: 'behind', name: 'Уходящее', description: 'События, которые проходят или завершаются' },
    { id: 'crown', name: 'Возможное будущее', description: 'События, которые могут произойти' },
    { id: 'ahead', name: 'Наступающее', description: 'Ближайшее будущее, надвигающиеся события' },
    { id: 'self', name: 'Я сам', description: 'Ваше отношение к ситуации' },
    { id: 'environ', name: 'Окружение', description: 'Влияние окружающих и обстоятельств' },
    { id: 'hopes', name: 'Надежды и страхи', description: 'Ваши ожидания и опасения' },
    { id: 'outcome', name: 'Итог', description: 'Конечный результат развития ситуации' }
  ];
  
  async function submitQuestion() {
    if (!question.trim()) {
      error = 'Пожалуйста, введите ваш вопрос';
      return;
    }
    
    // Сбрасываем ошибку
    error = null;
    step = 'loading';
    loading = true;
    
    try {
      // Отправляем запрос на сервер
      const response = await fetch('/api/tarot/celtic-cross', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          telegram_id: user?.id,
          question: question
        })
      });
      
      if (!response.ok) {
        throw new Error(`Ошибка HTTP: ${response.status}`);
      }
      
      const data = await response.json();
      
      if (data.error) {
        error = data.error;
        step = 'question';
      } else {
        cards = data.cards.map((card, index) => ({
          ...card,
          position: positions[index].id,
          position_name: positions[index].name,
          position_description: positions[index].description
        }));
        interpretation = data.interpretation || '';
        step = 'result';
      }
    } catch (err) {
      console.error('Ошибка при получении расклада:', err);
      error = 'Не удалось выполнить расклад. Попробуйте позже.';
      step = 'question';
    } finally {
      loading = false;
    }
  }
  
  function resetSpread() {
    question = '';
    cards = [];
    interpretation = '';
    step = 'question';
    error = null;
  }
</script>

<div class="celtic-cross">
  <h2 class="mb-4 text-center fw-bold">Кельтский крест</h2>
  
  {#if step === 'question'}
    <div class="card border-0 shadow mb-4">
      <div class="card-body p-4">
        <h5 class="card-title mb-3">Задайте свой вопрос</h5>
        <p class="text-muted mb-4">Кельтский крест - один из самых информативных и сложных раскладов, позволяющий получить детальный анализ ситуации и перспектив её развития.</p>
        
        {#if error}
          <div class="alert alert-danger" role="alert">
            {error}
          </div>
        {/if}
        
        <div class="mb-3">
          <label for="question" class="form-label">Ваш вопрос:</label>
          <textarea 
            id="question" 
            class="form-control" 
            rows="3"
            placeholder="Например: Как будут развиваться события в моей жизни в ближайшие полгода?"
            bind:value={question}
          ></textarea>
        </div>
        
        <div class="d-grid gap-2">
          <button class="btn btn-primary" on:click={submitQuestion}>
            Получить расклад
          </button>
          <button class="btn btn-outline-secondary" on:click={onBack}>
            Вернуться к выбору
          </button>
        </div>
      </div>
    </div>
    
    <div class="card bg-dark bg-opacity-25 border-0">
      <div class="card-body p-4">
        <h5 class="card-title">О раскладе "Кельтский крест"</h5>
        <p>Этот расклад из 10 карт дает глубокий и всесторонний анализ ситуации:</p>
        <ul>
          <li><strong>Текущая ситуация</strong> - центр проблемы</li>
          <li><strong>Преграда</strong> - то, что мешает или влияет на ситуацию</li>
          <li><strong>Основание</strong> - корни ситуации</li>
          <li><strong>Уходящее</strong> - прошлые события, теряющие влияние</li>
          <li><strong>Возможное будущее</strong> - потенциальное развитие событий</li>
          <li><strong>Наступающее</strong> - ближайшее будущее</li>
          <li><strong>Я сам</strong> - ваше отношение к ситуации</li>
          <li><strong>Окружение</strong> - внешнее влияние</li>
          <li><strong>Надежды и страхи</strong> - ваши ожидания и опасения</li>
          <li><strong>Итог</strong> - конечный результат</li>
        </ul>
      </div>
    </div>
    
  {:else if step === 'loading'}
    <div class="d-flex justify-content-center align-items-center" style="height: 50vh;">
      <div class="text-center">
        <div class="spinner-border text-primary mb-3" style="width: 3rem; height: 3rem;" role="status">
          <span class="visually-hidden">Загрузка...</span>
        </div>
        <p>Выполняется расклад "Кельтский крест"...</p>
        <p class="text-muted small">Это может занять некоторое время</p>
      </div>
    </div>
    
  {:else if step === 'result'}
    <div class="card border-0 shadow mb-4">
      <div class="card-header bg-dark bg-opacity-25 py-3">
        <h5 class="card-title mb-0 text-center">Ваш вопрос:</h5>
        <p class="mb-0 text-center mt-2 fst-italic">"{question}"</p>
      </div>
      <div class="card-body p-4">
        <div class="celtic-cross-layout mb-4">
          <!-- Визуальное представление расклада кельтский крест -->
          <div class="celtic-grid">
            {#each cards as card, index}
              <div class="celtic-position position-{positions[index].id}">
                <div class="position-badge">
                  <span class="badge rounded-pill bg-secondary">{index + 1}</span>
                </div>
                <div class="tarot-card-mini {card.is_reversed ? 'reversed' : ''}">
                  {#if card.image_url}
                    <img 
                      src={card.image_url} 
                      alt={card.name} 
                      class="img-fluid rounded shadow"
                    />
                  {:else}
                    <div class="placeholder-card-mini">
                      <span>{card.name.substring(0, 1)}</span>
                    </div>
                  {/if}
                </div>
              </div>
            {/each}
          </div>
        </div>
        
        <!-- Список карт с подробной информацией -->
        <h5 class="mb-3">Карты в раскладе:</h5>
        <div class="row row-cols-1 row-cols-md-2 g-4 mb-4">
          {#each cards as card, index}
            <div class="col">
              <div class="card h-100 bg-dark bg-opacity-10 border-0">
                <div class="card-body">
                  <div class="d-flex align-items-center mb-2">
                    <span class="badge rounded-pill bg-secondary me-2">{index + 1}</span>
                    <h6 class="card-title mb-0">{positions[index].name}</h6>
                  </div>
                  <p class="card-text small text-muted mb-2">{positions[index].description}</p>
                  <div class="d-flex align-items-center mt-3">
                    {#if card.image_url}
                      <div class="me-3" style="width: 40px; height: 60px; overflow: hidden;">
                        <img 
                          src={card.image_url} 
                          alt={card.name} 
                          class="img-fluid rounded shadow {card.is_reversed ? 'rotate-180' : ''}"
                        />
                      </div>
                    {:else}
                      <div class="me-3 placeholder-card-sm {card.is_reversed ? 'rotate-180' : ''}">
                        {card.name.substring(0, 1)}
                      </div>
                    {/if}
                    <div>
                      <p class="mb-0 fw-bold">{card.name}</p>
                      <p class="mb-0 small text-muted">{card.is_reversed ? 'Перевернутая' : 'Прямая'}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          {/each}
        </div>
        
        <hr class="my-4">
        
        <h5 class="text-primary mb-3">Интерпретация расклада:</h5>
        <div class="interpretation">
          {#if interpretation}
            <p class="mb-0">{interpretation}</p>
          {:else}
            <p class="mb-0 text-muted">Интерпретация недоступна.</p>
          {/if}
        </div>
      </div>
    </div>
    
    <div class="text-center mt-4">
      <button class="btn btn-primary me-2" on:click={() => window.Telegram?.WebApp?.close()}>
        Поделиться в чате
      </button>
      <button class="btn btn-outline-secondary me-2" on:click={resetSpread}>
        Новый расклад
      </button>
      <button class="btn btn-outline-secondary" on:click={onBack}>
        Вернуться к выбору
      </button>
    </div>
  {/if}
</div>

<style>
  /* Стили для визуального представления расклада "Кельтский крест" */
  .celtic-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    grid-template-rows: repeat(5, 60px);
    gap: 5px;
    margin: 0 auto;
    max-width: 300px;
    position: relative;
  }
  
  .celtic-position {
    position: relative;
  }
  
  .position-badge {
    position: absolute;
    top: -5px;
    left: -5px;
    z-index: 2;
  }
  
  .tarot-card-mini {
    width: 100%;
    height: 100%;
    max-width: 40px;
    max-height: 60px;
    margin: 0 auto;
    transition: transform 0.3s ease;
  }
  
  .tarot-card-mini.reversed img,
  .tarot-card-mini.reversed .placeholder-card-mini {
    transform: rotate(180deg);
  }
  
  .placeholder-card-mini {
    width: 100%;
    height: 100%;
    background: linear-gradient(135deg, #2c3e50, #4a6572);
    border-radius: 5px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-weight: bold;
  }
  
  .placeholder-card-sm {
    width: 40px;
    height: 60px;
    background: linear-gradient(135deg, #2c3e50, #4a6572);
    border-radius: 5px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-weight: bold;
  }
  
  .rotate-180 {
    transform: rotate(180deg);
  }
  
  /* Размещение позиций в сетке */
  .position-current {
    grid-column: 2;
    grid-row: 2 / span 2;
  }
  
  .position-cross {
    grid-column: 3;
    grid-row: 2 / span 2;
  }
  
  .position-below {
    grid-column: 2;
    grid-row: 4;
  }
  
  .position-crown {
    grid-column: 2;
    grid-row: 1;
  }
  
  .position-behind {
    grid-column: 1;
    grid-row: 2 / span 2;
  }
  
  .position-ahead {
    grid-column: 4;
    grid-row: 2 / span 2;
  }
  
  .position-self {
    grid-column: 4;
    grid-row: 4;
  }
  
  .position-environ {
    grid-column: 4;
    grid-row: 5;
  }
  
  .position-hopes {
    grid-column: 3;
    grid-row: 5;
  }
  
  .position-outcome {
    grid-column: 2;
    grid-row: 5;
  }
</style>