<script>
  import { location, push } from 'svelte-spa-router';
  
  // Function to check if a route is active
  function isActive(route) {
    return $location === route;
  }
  
  // Function to navigate to a route
  function navigate(route) {
    push(route);
  }
</script>

<nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
  <div class="container">
    <a class="navbar-brand" href="/" on:click|preventDefault={() => navigate('/')}>
      <img src="/static/icon.png" alt="Tarot" width="40" height="40">
      Tarot Bot Админ
    </a>
    <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
      <span class="navbar-toggler-icon"></span>
    </button>
    <div class="collapse navbar-collapse" id="navbarNav">
      <ul class="navbar-nav">
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/')} href="/" on:click|preventDefault={() => navigate('/')}>
            Панель управления
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/bot-texts')} href="/bot-texts" on:click|preventDefault={() => navigate('/bot-texts')}>
            Тексты бота
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/tarot-cards')} href="/tarot-cards" on:click|preventDefault={() => navigate('/tarot-cards')}>
            Карты Таро
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/openai-prompts')} href="/openai-prompts" on:click|preventDefault={() => navigate('/openai-prompts')}>
            Промпты AI
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/users')} href="/users" on:click|preventDefault={() => navigate('/users')}>
            Пользователи
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/readings')} href="/readings" on:click|preventDefault={() => navigate('/readings')}>
            Чтения
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/buttons')} href="/buttons" on:click|preventDefault={() => navigate('/buttons')}>
            Кнопки бота
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/statistics')} href="/statistics" on:click|preventDefault={() => navigate('/statistics')}>
            Статистика
          </a>
        </li>
        <li class="nav-item">
          <a class="nav-link" class:active={isActive('/api-docs')} href="/api-docs" on:click|preventDefault={() => navigate('/api-docs')}>
            API
          </a>
        </li>
      </ul>
    </div>
  </div>
</nav>

<style>
  .navbar-brand {
    display: flex;
    align-items: center;
  }
  
  .navbar-brand img {
    margin-right: 10px;
  }
</style>