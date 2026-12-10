<script>
  // Placeholder component for API Documentation
</script>

<div class="container">
  <h2 class="mb-4">API Документация</h2>
  
  <div class="card mb-4">
    <div class="card-body">
      <h5 class="card-title">OpenAPI Документация</h5>
      <p class="card-text">Полная документация API доступна в форматах Swagger UI и ReDoc.</p>
      <a href="/docs" target="_blank" class="btn btn-primary me-2">Swagger UI</a>
      <a href="/redoc" target="_blank" class="btn btn-secondary">ReDoc</a>
    </div>
  </div>

  <div class="card">
    <div class="card-body">
      <h5 class="card-title">Примеры запросов</h5>

      <h6 class="mt-3">Получение всех текстов бота</h6>
      <pre class="json"><code>GET /api/bot-texts</code></pre>

      <h6 class="mt-3">Обновление текста бота</h6>
      <pre class="json"><code>PUT /api/bot-text/key/&#123;key&#125;

&#123;
  "text": "Новый текст"
&#125;</code></pre>

      <h6 class="mt-3">Получение карты по ID</h6>
      <pre class="json"><code>GET /api/card/&#123;card_id&#125;</code></pre>

      <h6 class="mt-3">Получение случайной карты</h6>
      <pre class="json"><code>GET /api/card/random</code></pre>
    </div>
  </div>
</div>

<style>
  pre.json {
    background-color: var(--bs-dark);
    color: var(--bs-light);
    padding: 1rem;
    border-radius: 0.5rem;
    overflow-x: auto;
  }
</style>