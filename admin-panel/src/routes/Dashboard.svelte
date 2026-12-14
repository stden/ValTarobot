<script>
  import { push } from 'svelte-spa-router';
  
  // Function to navigate to a route
  function navigate(route) {
    push(route);
  }
  
  // Props
  export let notFound = false;
</script>

{#if notFound}
  <div class="alert alert-danger">
    <h4 class="alert-heading">Страница не найдена!</h4>
    <p>Запрошенная страница не существует. Вернитесь на <a href="/" on:click|preventDefault={() => navigate('/')}>главную страницу</a>.</p>
  </div>
{:else}
  <h2 class="mb-4">Панель управления Тароботом</h2>
  <div class="row">
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Тексты бота</h5>
          <p class="card-text">Управление всеми текстами, которые использует бот при общении с пользователями.</p>
          <button class="btn btn-primary" on:click={() => navigate('/bot-texts')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Карты Таро</h5>
          <p class="card-text">Просмотр и редактирование информации о картах Таро.</p>
          <button class="btn btn-primary" on:click={() => navigate('/tarot-cards')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Промпты OpenAI</h5>
          <p class="card-text">Настройка промптов для генерации текстов с помощью OpenAI.</p>
          <button class="btn btn-primary" on:click={() => navigate('/openai-prompts')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Пользователи</h5>
          <p class="card-text">Просмотр и управление пользователями бота.</p>
          <button class="btn btn-primary" on:click={() => navigate('/users')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Чтения</h5>
          <p class="card-text">История чтений Таро, выполненных пользователями.</p>
          <button class="btn btn-primary" on:click={() => navigate('/readings')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Кнопки бота</h5>
          <p class="card-text">Управление кнопками и их видимостью в интерфейсе бота.</p>
          <button class="btn btn-primary" on:click={() => navigate('/buttons')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">Статистика</h5>
          <p class="card-text">Просмотр статистики использования бота.</p>
          <button class="btn btn-primary" on:click={() => navigate('/statistics')}>Открыть</button>
        </div>
      </div>
    </div>
    <div class="col-md-4 mb-4">
      <div class="card h-100">
        <div class="card-body">
          <h5 class="card-title">API Документация</h5>
          <p class="card-text">Документация по API бота.</p>
          <button class="btn btn-primary" on:click={() => navigate('/api-docs')}>Открыть</button>
        </div>
      </div>
    </div>
  </div>

  <div class="card mt-4">
    <div class="card-body">
      <h5 class="card-title">Состояние системы</h5>
      <div id="system-status">
        <div class="d-flex justify-content-center">
          <div class="spinner-border text-primary" role="status">
            <span class="visually-hidden">Загрузка...</span>
          </div>
        </div>
        <p class="text-center mt-2">Получение статуса системы...</p>
      </div>
    </div>
  </div>
{/if}