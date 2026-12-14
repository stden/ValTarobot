<script>
  export let onSelect;
  
  const readingOptions = [
    {
      id: 'daily',
      title: 'Карта дня',
      description: 'Получите ежедневное предсказание на основе одной карты Таро',
      icon: '☀️',
      color: 'primary'
    },
    {
      id: 'three-card',
      title: 'Расклад из трех карт',
      description: 'Прошлое, настоящее, будущее - классический расклад для ответа на вопрос',
      icon: '🔮',
      color: 'success'
    },
    {
      id: 'celtic-cross',
      title: 'Кельтский крест',
      description: 'Подробный расклад из 10 карт для глубокого анализа ситуации',
      icon: '✨',
      color: 'info'
    },
    {
      id: 'profile',
      title: 'Мой профиль',
      description: 'Настройки профиля и персональная информация',
      icon: '👤',
      color: 'secondary'
    },
    {
      id: 'history',
      title: 'История раскладов',
      description: 'Просмотр ваших предыдущих раскладов Таро',
      icon: '📜',
      color: 'warning'
    }
  ];
</script>

<div class="reading-selection">
  <header class="mb-4 text-center">
    <h1 class="display-5 fw-bold mt-3 mb-3">Таро бот</h1>
    <p class="lead mb-4">Выберите тип гадания или действие:</p>
  </header>
  
  <div class="row g-4">
    {#each readingOptions as option}
      <div class="col-12">
        <div 
          class="mini-app-card card bg-{option.color} bg-opacity-25 mb-3 shadow" 
          on:click={() => onSelect(option.id)}
        >
          <div class="card-body p-4">
            <div class="d-flex align-items-center">
              <div class="fs-1 me-3">{option.icon}</div>
              <div>
                <h5 class="card-title mb-1">{option.title}</h5>
                <p class="card-text text-opacity-75">{option.description}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    {/each}
  </div>
  
  <footer class="text-center mt-4 text-muted small">
    <p>© 2025 Таро бот | Все права защищены</p>
  </footer>
</div>

<style>
  .reading-selection {
    max-width: 600px;
    margin: 0 auto;
  }
</style>