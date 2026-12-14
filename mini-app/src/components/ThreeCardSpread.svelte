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
  
  // Позиции карт в раскладе
  const positions = [
    { id: 'past', name: 'Прошлое', description: 'События из прошлого, влияющие на ситуацию' },
    { id: 'present', name: 'Настоящее', description: 'Текущее положение дел' },
    { id: 'future', name: 'Будущее', description: 'Возможное развитие событий' }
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
      const response = await fetch('/api/tarot/three-card', {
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

<div class="three-card-spread">
  <h2 class="mb-4 text-center fw-bold">Расклад из трех карт</h2>
  
  {#if step === 'question'}
    <div class="card border-0 shadow mb-4">
      <div class="card-body p-4">
        <h5 class="card-title mb-3">Задайте свой вопрос</h5>
        <p class="text-muted mb-4">Сформулируйте вопрос, на который вы хотите получить ответ. Расклад из трех карт представит прошлое, настоящее и будущее ситуации.</p>
        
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
            placeholder="Например: Как будут развиваться мои отношения в ближайшем будущем?"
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
        <h5 class="card-title">О раскладе из трех карт</h5>
        <p>Этот классический расклад помогает увидеть развитие ситуации во времени:</p>
        <ul>
          <li><strong>Прошлое</strong> - показывает события или влияния из прошлого</li>
          <li><strong>Настоящее</strong> - отражает текущее положение дел</li>
          <li><strong>Будущее</strong> - указывает на возможное развитие событий</li>
        </ul>
      </div>
    </div>
    
  {:else if step === 'loading'}
    <div class="d-flex justify-content-center align-items-center" style="height: 50vh;">
      <div class="text-center">
        <div class="spinner-border text-primary mb-3" style="width: 3rem; height: 3rem;" role="status">
          <span class="visually-hidden">Загрузка...</span>
        </div>
        <p>Выполняется расклад карт Таро...</p>
      </div>
    </div>
    
  {:else if step === 'result'}
    <div class="card border-0 shadow mb-4">
      <div class="card-header bg-dark bg-opacity-25 py-3">
        <h5 class="card-title mb-0 text-center">Ваш вопрос:</h5>
        <p class="mb-0 text-center mt-2 fst-italic">"{question}"</p>
      </div>
      <div class="card-body p-4">
        <div class="three-card-layout mb-4">
          {#each cards as card, index}
            <div class="card-position">
              <div class="position-label mb-2">
                <span class="badge rounded-pill bg-secondary">{positions[index].name}</span>
              </div>
              
              <div class="tarot-card-container mb-3">
                {#if card.image_url}
                  <img 
                    src={card.image_url} 
                    alt={card.name} 
                    class="tarot-card img-fluid rounded shadow {card.is_reversed ? 'reversed' : ''}"
                  />
                {:else}
                  <div class="placeholder-card {card.is_reversed ? 'reversed' : ''}">
                    <div class="card-placeholder-content">
                      <p class="fs-5 mb-0">{card.name}</p>
                      <p class="text-muted small">{card.is_reversed ? 'Перевернута' : 'Прямая'}</p>
                    </div>
                  </div>
                {/if}
              </div>
              
              <h6 class="card-name">{card.name}</h6>
              <p class="card-position-status small text-muted">
                {card.is_reversed ? 'Перевернутая' : 'Прямая'}
              </p>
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
  .three-card-layout {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
  }
  
  .card-position {
    flex: 1;
    min-width: 100px;
    text-align: center;
    margin-bottom: 1rem;
  }
  
  .tarot-card {
    width: 100%;
    max-width: 120px;
    height: auto;
    transition: transform 0.5s ease;
  }
  
  .tarot-card.reversed {
    transform: rotate(180deg);
  }
  
  .placeholder-card {
    width: 100%;
    max-width: 120px;
    aspect-ratio: 3/5;
    margin: 0 auto;
    background: linear-gradient(135deg, #2c3e50, #4a6572);
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    text-align: center;
    transition: transform 0.5s ease;
  }
  
  .placeholder-card.reversed {
    transform: rotate(180deg);
  }
  
  .card-placeholder-content {
    padding: 0.5rem;
  }
  
  @media (max-width: 768px) {
    .three-card-layout {
      flex-direction: column;
      align-items: center;
    }
    
    .card-position {
      width: 100%;
      margin-bottom: 2rem;
    }
  }
</style>