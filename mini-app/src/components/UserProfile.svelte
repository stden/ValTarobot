<script>
  import { onMount } from 'svelte';
  
  export let user;
  export let onBack;
  
  let loading = true;
  let error = null;
  let userProfile = null;
  let editing = false;
  
  // Форма редактирования
  let formData = {
    display_name: '',
    gender: ''
  };
  
  // Загрузка профиля пользователя
  onMount(async () => {
    try {
      loading = true;
      // Получение данных профиля с сервера
      const response = await fetch('/api/user/profile', {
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
        userProfile = data;
        
        // Инициализируем форму редактирования
        formData = {
          display_name: userProfile.display_name || '',
          gender: userProfile.gender || ''
        };
      }
    } catch (err) {
      console.error('Ошибка при получении профиля:', err);
      error = 'Не удалось загрузить профиль. Попробуйте позже.';
    } finally {
      loading = false;
    }
  });
  
  // Обновление профиля
  async function updateProfile() {
    try {
      loading = true;
      error = null;
      
      // Отправляем обновленные данные на сервер
      const response = await fetch('/api/user/update-profile', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          telegram_id: user?.id,
          display_name: formData.display_name,
          gender: formData.gender
        })
      });
      
      if (!response.ok) {
        throw new Error(`Ошибка HTTP: ${response.status}`);
      }
      
      const data = await response.json();
      
      if (data.error) {
        error = data.error;
      } else {
        userProfile = data;
        editing = false;
      }
    } catch (err) {
      console.error('Ошибка при обновлении профиля:', err);
      error = 'Не удалось обновить профиль. Попробуйте позже.';
    } finally {
      loading = false;
    }
  }
  
  function startEditing() {
    editing = true;
  }
  
  function cancelEditing() {
    formData = {
      display_name: userProfile.display_name || '',
      gender: userProfile.gender || ''
    };
    editing = false;
  }
</script>

<div class="user-profile">
  <h2 class="mb-4 text-center fw-bold">Мой профиль</h2>
  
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
  {:else if userProfile}
    <div class="card border-0 shadow mb-4">
      <div class="card-body p-4">
        {#if !editing}
          <!-- Просмотр профиля -->
          <div class="d-flex align-items-center mb-4">
            <div class="avatar-container me-3">
              {#if user?.photo_url}
                <img src={user.photo_url} class="avatar-img rounded-circle" alt="Аватар" />
              {:else}
                <div class="avatar-placeholder rounded-circle bg-primary text-white">
                  {userProfile.first_name ? userProfile.first_name.charAt(0).toUpperCase() : '?'}
                </div>
              {/if}
            </div>
            <div>
              <h5 class="mb-0">{userProfile.display_name || user?.first_name || 'Пользователь'}</h5>
              <p class="text-muted mb-0">
                {#if userProfile.username}@{userProfile.username}{/if}
              </p>
            </div>
            <div class="ms-auto">
              <button class="btn btn-sm btn-outline-primary" on:click={startEditing}>
                Редактировать
              </button>
            </div>
          </div>
          
          <div class="profile-info">
            <div class="mb-3">
              <h6 class="text-muted mb-2">Имя в Таро боте:</h6>
              <p class="mb-0">{userProfile.display_name || 'Не указано'}</p>
            </div>
            
            <div class="mb-3">
              <h6 class="text-muted mb-2">Пол:</h6>
              <p class="mb-0">
                {#if userProfile.gender === 'male'}
                  Мужской
                {:else if userProfile.gender === 'female'}
                  Женский
                {:else}
                  Не указан
                {/if}
              </p>
            </div>
            
            <div class="mb-3">
              <h6 class="text-muted mb-2">Дата регистрации:</h6>
              <p class="mb-0">
                {userProfile.created_at 
                  ? new Date(userProfile.created_at).toLocaleDateString('ru-RU') 
                  : 'Неизвестно'}
              </p>
            </div>
          </div>
        {:else}
          <!-- Редактирование профиля -->
          <h5 class="mb-3">Редактирование профиля</h5>
          
          {#if error}
            <div class="alert alert-danger" role="alert">
              {error}
            </div>
          {/if}
          
          <div class="mb-3">
            <label for="display_name" class="form-label">Имя в Таро боте:</label>
            <input 
              type="text" 
              class="form-control" 
              id="display_name" 
              placeholder="Как к вам обращаться?" 
              bind:value={formData.display_name}
            />
            <div class="form-text">Это имя будет использоваться при обращении к вам в чтениях Таро</div>
          </div>
          
          <div class="mb-4">
            <label class="form-label">Пол:</label>
            <div>
              <div class="form-check form-check-inline">
                <input 
                  class="form-check-input" 
                  type="radio" 
                  name="gender" 
                  id="gender-male" 
                  value="male" 
                  bind:group={formData.gender}
                />
                <label class="form-check-label" for="gender-male">Мужской</label>
              </div>
              <div class="form-check form-check-inline">
                <input 
                  class="form-check-input" 
                  type="radio" 
                  name="gender" 
                  id="gender-female" 
                  value="female" 
                  bind:group={formData.gender}
                />
                <label class="form-check-label" for="gender-female">Женский</label>
              </div>
            </div>
          </div>
          
          <div class="d-flex justify-content-end">
            <button class="btn btn-outline-secondary me-2" on:click={cancelEditing}>
              Отмена
            </button>
            <button class="btn btn-primary" on:click={updateProfile} disabled={loading}>
              {loading ? 'Сохранение...' : 'Сохранить'}
            </button>
          </div>
        {/if}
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
  .avatar-container {
    width: 64px;
    height: 64px;
    overflow: hidden;
  }
  
  .avatar-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
  
  .avatar-placeholder {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.5rem;
    font-weight: bold;
  }
</style>