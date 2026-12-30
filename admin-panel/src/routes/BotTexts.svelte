<script>
  import { onMount } from 'svelte';
  
  // State
  let texts = [];
  let loading = true;
  let error = null;
  let searchQuery = '';
  
  // Modal state
  let editingText = null;
  let editingTextContent = '';
  let showModal = false;
  
  // Fetch texts on mount
  onMount(async () => {
    await loadTexts();
  });
  
  // Load texts from API
  async function loadTexts() {
    loading = true;
    error = null;
    
    try {
      const response = await fetch('/api/bot-texts');
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      texts = await response.json();
    } catch (e) {
      error = `Ошибка при загрузке текстов: ${e.message}`;
      console.error(error);
    } finally {
      loading = false;
    }
  }
  
  // Filter texts based on search query
  $: filteredTexts = searchQuery 
    ? texts.filter(text => 
        text.key.toLowerCase().includes(searchQuery.toLowerCase()) || 
        text.text.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : texts;
  
  // Open edit modal
  async function openEditModal(key) {
    loading = true;
    
    try {
      const response = await fetch(`/api/bot-text/key/${key}`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const textData = await response.json();
      editingText = textData;
      editingTextContent = textData.text;
      showModal = true;
    } catch (e) {
      error = `Ошибка при загрузке текста: ${e.message}`;
      console.error(error);
    } finally {
      loading = false;
    }
  }
  
  // Save edited text
  async function saveText() {
    loading = true;
    
    try {
      const response = await fetch(`/api/bot-text/key/${editingText.key}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ text: editingTextContent })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const result = await response.json();
      
      if (result.success) {
        showModal = false;
        await loadTexts();
      } else {
        throw new Error(result.detail || 'Неизвестная ошибка');
      }
    } catch (e) {
      error = `Ошибка при сохранении текста: ${e.message}`;
      console.error(error);
    } finally {
      loading = false;
    }
  }
  
  // Handle search
  function handleSearch() {
    // The filtering is reactive, so we don't need to do anything here
  }
  
  // Add new text (placeholder)
  function addNewText() {
    alert('Функция добавления текста будет реализована в следующей версии.');
  }
</script>

<div class="d-flex justify-content-between align-items-center mb-4">
  <h2>Тексты бота</h2>
  <button class="btn btn-success" on:click={addNewText}>
    <i class="bi bi-plus-circle"></i> Добавить текст
  </button>
</div>

<div class="card mb-4">
  <div class="card-body">
    <div class="input-group">
      <input 
        type="text" 
        class="form-control" 
        placeholder="Поиск по ключу или содержимому..." 
        bind:value={searchQuery}
        on:keyup={(e) => e.key === 'Enter' && handleSearch()}
      >
      <button class="btn btn-primary" type="button" on:click={handleSearch}>
        <i class="bi bi-search"></i> Поиск
      </button>
    </div>
  </div>
</div>

{#if error}
  <div class="alert alert-danger">
    {error}
  </div>
{/if}

{#if loading}
  <div class="d-flex justify-content-center my-5">
    <div class="spinner-border text-primary" role="status">
      <span class="visually-hidden">Загрузка...</span>
    </div>
  </div>
{:else if filteredTexts.length === 0}
  <div class="alert alert-info">
    {searchQuery ? 'Тексты не найдены. Попробуйте изменить поисковый запрос.' : 'Тексты бота не найдены. Добавьте первый текст с помощью кнопки "Добавить текст".'}
  </div>
{:else}
  <div class="row">
    {#each filteredTexts as text (text.key)}
      <div class="col-md-4 mb-4">
        <div class="card h-100">
          <div class="card-header">
            <button class="btn btn-primary btn-sm" on:click={() => openEditModal(text.key)}>
              Редактировать
            </button>
          </div>
          <div class="card-body">
            <h5 class="card-title">{text.key}</h5>
            <p class="card-text" style="white-space: pre-wrap;">{text.text}</p>
          </div>
        </div>
      </div>
    {/each}
  </div>
{/if}

<!-- Modal for editing text -->
{#if showModal}
  <div class="modal fade show" style="display: block; background-color: rgba(0,0,0,0.5);" tabindex="-1">
    <div class="modal-dialog modal-lg">
      <div class="modal-content">
        <div class="modal-header">
          <h5 class="modal-title">Редактирование текста</h5>
          <button type="button" class="btn-close" on:click={() => showModal = false}></button>
        </div>
        <div class="modal-body">
          <form>
            <div class="mb-3">
              <label for="edit-text-key-display" class="form-label">Ключ</label>
              <input type="text" class="form-control" id="edit-text-key-display" value={editingText.key} disabled>
            </div>
            <div class="mb-3">
              <label for="edit-text-description" class="form-label">Описание</label>
              <input type="text" class="form-control" id="edit-text-description" value={editingText.description || ''} disabled>
            </div>
            <div class="mb-3">
              <label for="edit-text-content" class="form-label">Текст</label>
              <textarea class="form-control text-editor" id="edit-text-content" rows="6" bind:value={editingTextContent}></textarea>
            </div>
          </form>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" on:click={() => showModal = false}>Отмена</button>
          <button type="button" class="btn btn-primary" on:click={saveText} disabled={loading}>
            {#if loading}
              <span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
              Сохранение...
            {:else}
              Сохранить
            {/if}
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}