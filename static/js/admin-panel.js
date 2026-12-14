/**
 * Admin Panel JavaScript
 * This file contains the JavaScript code for the Tarot Bot Admin Panel.
 * It handles loading data, updating the UI, and interacting with the API.
 */

// Wait for the DOM to be fully loaded before initializing
document.addEventListener('DOMContentLoaded', function() {
    // Initialize the admin panel
    initAdminPanel();
});

/**
 * Initialize the admin panel functionality
 */
function initAdminPanel() {
    // Set up tab navigation
    initTabNavigation();

    // Load initial data
    loadSystemStatus();

    // Set up event listeners for the dashboard buttons
    setupDashboardButtons();

    // Set up event listeners for other buttons
    setupButtonEventListeners();
}

/**
 * Initialize tab navigation
 */
function initTabNavigation() {
    // Bootstrap tabs initialization
    const triggerTabList = [].slice.call(document.querySelectorAll('#myTab button'));
    triggerTabList.forEach(function(triggerEl) {
        const tabTrigger = new bootstrap.Tab(triggerEl);

        triggerEl.addEventListener('click', function(event) {
            event.preventDefault();
            tabTrigger.show();

            // Load data when switching to specific tabs
            const targetId = triggerEl.getAttribute('data-bs-target').substring(1);
            loadTabData(targetId);
        });
    });
}

/**
 * Load data for a specific tab
 * @param {string} tabId - The ID of the tab to load data for
 */
function loadTabData(tabId) {
    switch(tabId) {
        case 'bot-texts':
            loadBotTexts();
            break;
        case 'tarot-cards':
            loadTarotCards();
            break;
        case 'openai-prompts':
            loadOpenAIPrompts();
            break;
        case 'users':
            loadUsers();
            break;
        case 'readings':
            loadReadings();
            break;
        case 'buttons':
            loadButtons();
            break;
        case 'statistics':
            loadStatistics();
            break;
    }
}

/**
 * Set up event listeners for dashboard buttons
 */
function setupDashboardButtons() {
    document.querySelectorAll('.show-tab-btn').forEach(button => {
        button.addEventListener('click', function(event) {
            event.preventDefault();
            const tabTarget = this.getAttribute('data-bs-target');
            const tabEl = document.querySelector(`#myTab button[data-bs-target="${tabTarget}"]`);
            const tab = new bootstrap.Tab(tabEl);
            tab.show();

            // Load data for the selected tab
            const targetId = tabTarget.substring(1); // Remove the # character
            loadTabData(targetId);
        });
    });
}

/**
 * Set up event listeners for other buttons
 */
function setupButtonEventListeners() {
    // Edit text button
    document.getElementById('save-text-btn')?.addEventListener('click', saveText);

    // New text button
    document.getElementById('new-text-btn')?.addEventListener('click', function() {
        alert('Функция добавления текста будет реализована в следующей версии.');
    });

    // New card button
    document.getElementById('new-card-btn')?.addEventListener('click', function() {
        alert('Функция добавления карты будет реализована в следующей версии.');
    });

    // Save prompt button
    document.getElementById('save-prompt-btn')?.addEventListener('click', savePrompt);

    // Save button button
    document.getElementById('save-button-btn')?.addEventListener('click', saveButton);

    // Save card button
    document.getElementById('save-card-btn')?.addEventListener('click', saveCard);

    // Bot texts search field - filter on each keystroke
    document.getElementById('text-search')?.addEventListener('input', function() {
        const query = this.value;
        const filteredTexts = filterBotTexts(query);
        displayBotTexts(filteredTexts);
    });

    // Bot texts search button
    document.getElementById('search-texts-btn')?.addEventListener('click', function() {
        const query = document.getElementById('text-search').value;
        const filteredTexts = filterBotTexts(query);
        displayBotTexts(filteredTexts);
    });
}

/**
 * Load system status
 */
function loadSystemStatus() {
    document.getElementById('status-loading').style.display = 'block';
    fetch('/health')
        .then(response => response.json())
        .then(data => {
            const statusElement = document.getElementById('system-status');
            const statusClass = data.status === 'ok' ? 'text-success' : 'text-danger';
            const statusText = data.status === 'ok' ? 'Работает' : 'Проблемы';
            const dbStatusClass = data.database === 'connected' ? 'text-success' : 'text-danger';
            const dbStatusText = data.database === 'connected' ? 'Подключена' : 'Отключена';

            statusElement.innerHTML = `
                <div class="row">
                    <div class="col-md-4">
                        <strong>Статус API:</strong> <span class="${statusClass}">${statusText}</span>
                    </div>
                    <div class="col-md-4">
                        <strong>База данных:</strong> <span class="${dbStatusClass}">${dbStatusText}</span>
                    </div>
                    <div class="col-md-4">
                        <strong>Время проверки:</strong> ${new Date(data.timestamp).toLocaleString()}
                    </div>
                </div>
                <div class="mt-2">
                    <strong>Сообщение:</strong> ${data.message}
                </div>
            `;
        })
        .catch(error => {
            document.getElementById('system-status').innerHTML = `
                <div class="alert alert-danger">
                    Ошибка при получении статуса системы: ${error.message}
                </div>
            `;
        })
        .finally(() => {
            document.getElementById('status-loading').style.display = 'none';
        });
}

// API Key for development - in production, this should be handled more securely
const API_KEY = 'dev_api_key';

// Store all bot texts for filtering
let allBotTexts = [];

/**
 * Filter bot texts based on search query
 * @param {string} query - The search query
 * @returns {Array} - Filtered bot texts
 */
function filterBotTexts(query) {
    if (!query) {
        return allBotTexts;
    }

    query = query.toLowerCase();
    return allBotTexts.filter(text => 
        text.key.toLowerCase().includes(query) || 
        text.text.toLowerCase().includes(query) || 
        (text.description && text.description.toLowerCase().includes(query))
    );
}

/**
 * Display bot texts in the UI
 * @param {Array} texts - The texts to display
 */
function displayBotTexts(texts) {
    const textList = document.getElementById('text-list');
    textList.innerHTML = '';

    if (texts.length === 0) {
        textList.innerHTML = `
            <div class="col-12">
                <div class="alert alert-info">
                    Тексты бота не найдены. Попробуйте изменить поисковый запрос или добавьте новый текст.
                </div>
            </div>
        `;
        return;
    }

    texts.forEach(text => {
        const card = document.createElement('div');
        card.className = 'col-md-4 mb-4';
        card.innerHTML = `
            <div class="card h-100">
                <div class="card-header">
                    <button class="btn btn-primary btn-sm edit-text-btn" data-key="${text.key}">
                        Редактировать
                    </button>
                </div>
                <div class="card-body">
                    <h5 class="card-title">${text.key}</h5>
                    <p class="card-text text-muted">${text.description || 'Нет описания'}</p>
                    <p class="card-text" style="white-space: pre-wrap;">${text.text}</p>
                </div>
            </div>
        `;
        textList.appendChild(card);
    });

    // Add event listeners for edit buttons
    document.querySelectorAll('.edit-text-btn').forEach(button => {
        button.addEventListener('click', function() {
            const key = this.dataset.key;
            openEditTextModal(key);
        });
    });
}

/**
 * Load bot texts
 */
function loadBotTexts() {
    document.getElementById('texts-loading').style.display = 'block';
    fetch('/api/bot-texts')
        .then(response => response.json())
        .then(data => {
            // Store all bot texts for filtering
            allBotTexts = data;

            // Get current search query
            const searchQuery = document.getElementById('text-search').value;

            // Filter and display texts
            const filteredTexts = filterBotTexts(searchQuery);
            displayBotTexts(filteredTexts);
        })
        .catch(error => {
            document.getElementById('text-list').innerHTML = `
                <div class="col-12">
                    <div class="alert alert-danger">
                        Ошибка при загрузке текстов: ${error.message}
                    </div>
                </div>
            `;
        })
        .finally(() => {
            document.getElementById('texts-loading').style.display = 'none';
        });
}

/**
 * Open the edit text modal
 * @param {string} key - The key of the text to edit
 */
function openEditTextModal(key) {
    fetch(`/api/bot-text/key/${key}`, {
        headers: {
            'X-API-Key': API_KEY
        }
    })
        .then(response => response.json())
        .then(data => {
            document.getElementById('edit-text-key').value = data.key;
            document.getElementById('edit-text-key-display').value = data.key;
            document.getElementById('edit-text-description').value = data.description || '';
            document.getElementById('edit-text-content').value = data.text;

            const modal = new bootstrap.Modal(document.getElementById('editTextModal'));
            modal.show();
        })
        .catch(error => {
            alert(`Ошибка при загрузке текста: ${error.message}`);
        });
}

/**
 * Save the edited text
 */
function saveText() {
    const key = document.getElementById('edit-text-key').value;
    const text = document.getElementById('edit-text-content').value;

    fetch(`/api/bot-text/key/${key}`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'X-API-Key': API_KEY
        },
        body: JSON.stringify({text})
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('editTextModal'));
                modal.hide();
                loadBotTexts();
            } else {
                alert(`Ошибка при сохранении текста: ${data.detail || 'Неизвестная ошибка'}`);
            }
        })
        .catch(error => {
            alert(`Ошибка при сохранении текста: ${error.message}`);
        });
}

// Additional functions for other tabs would be implemented here

/**
 * Load OpenAI prompts
 */
function loadOpenAIPrompts() {
    console.log('Loading OpenAI prompts...');
    document.getElementById('prompts-loading').style.display = 'block';
    fetch('/api/openai-prompts')
        .then(response => response.json())
        .then(data => {
            const promptList = document.getElementById('prompt-list');
            promptList.innerHTML = '';

            if (data.length === 0) {
                promptList.innerHTML = `
                    <div class="col-12">
                        <div class="alert alert-info">
                            Промпты AI не найдены. Добавьте первый промпт с помощью кнопки "Добавить промпт".
                        </div>
                    </div>
                `;
                return;
            }

            data.forEach(prompt => {
                const card = document.createElement('div');
                card.className = 'col-md-4 mb-4';
                card.innerHTML = `
                    <div class="card h-100">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h5 class="mb-0">${prompt.prompt_id}</h5>
                            <button class="btn btn-primary btn-sm edit-prompt-btn" data-id="${prompt.prompt_id}">
                                Редактировать
                            </button>
                        </div>
                        <div class="card-body">
                            <h6>Системный промпт:</h6>
                            <p class="card-text" style="white-space: pre-wrap;">${prompt.system_prompt || 'Не указан'}</p>
                            <h6>Шаблон пользовательского промпта:</h6>
                            <p class="card-text" style="white-space: pre-wrap;">${prompt.user_prompt_template}</p>
                            <div class="row mt-3">
                                <div class="col-md-6">
                                    <p><strong>Макс. токенов:</strong> ${prompt.max_tokens}</p>
                                </div>
                                <div class="col-md-6">
                                    <p><strong>Температура:</strong> ${prompt.temperature}</p>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
                promptList.appendChild(card);
            });

            // Add event listeners for edit buttons
            document.querySelectorAll('.edit-prompt-btn').forEach(button => {
                button.addEventListener('click', function() {
                    const promptId = this.dataset.id;
                    openEditPromptModal(promptId);
                });
            });
        })
        .catch(error => {
            document.getElementById('prompt-list').innerHTML = `
                <div class="col-12">
                    <div class="alert alert-danger">
                        Ошибка при загрузке промптов: ${error.message}
                    </div>
                </div>
            `;
        })
        .finally(() => {
            document.getElementById('prompts-loading').style.display = 'none';
        });
}

/**
 * Load users
 */
function loadUsers() {
    console.log('Loading users...');
    document.getElementById('users-loading').style.display = 'block';

    fetch('/api/users')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! Status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            const tableBody = document.getElementById('users-table-body');
            tableBody.innerHTML = '';

            if (data.length === 0) {
                tableBody.innerHTML = `
                    <tr>
                        <td colspan="6" class="text-center">
                            <div class="alert alert-info mb-0">
                                Пользователи не найдены.
                            </div>
                        </td>
                    </tr>
                `;
                return;
            }

            // Sort users by created_at date (newest first)
            data.sort((a, b) => {
                const dateA = a.created_at ? new Date(a.created_at) : new Date(0);
                const dateB = b.created_at ? new Date(b.created_at) : new Date(0);
                return dateB - dateA;
            });

            // Add users to the table
            data.forEach(user => {
                const row = document.createElement('tr');

                // Format dates
                const createdAt = user.created_at ? new Date(user.created_at).toLocaleString() : 'Н/Д';
                const lastReadingDate = user.last_reading_date ? new Date(user.last_reading_date).toLocaleString() : 'Н/Д';

                row.innerHTML = `
                    <td>${user.telegram_id}</td>
                    <td>${user.username || 'Н/Д'}</td>
                    <td>${user.first_name || 'Н/Д'}</td>
                    <td>${user.last_name || 'Н/Д'}</td>
                    <td>${createdAt}</td>
                    <td>${lastReadingDate}</td>
                `;

                tableBody.appendChild(row);
            });

            // Add summary row with statistics
            const statsRow = document.createElement('tr');
            statsRow.className = 'table-info';
            statsRow.innerHTML = `
                <td colspan="6" class="text-center">
                    <strong>Всего пользователей: ${data.length}</strong>
                </td>
            `;
            tableBody.appendChild(statsRow);
        })
        .catch(error => {
            document.getElementById('users-table-body').innerHTML = `
                <tr>
                    <td colspan="6" class="text-center">
                        <div class="alert alert-danger mb-0">
                            Ошибка при загрузке пользователей: ${error.message}
                        </div>
                    </td>
                </tr>
            `;
        })
        .finally(() => {
            document.getElementById('users-loading').style.display = 'none';
        });
}

/**
 * Load readings
 */
function loadReadings() {
    console.log('Loading readings...');
    // This function will be implemented in the future
    document.getElementById('readings-loading').style.display = 'block';
    setTimeout(() => {
        document.getElementById('readings-table-body').innerHTML = `
            <tr>
                <td colspan="6" class="text-center">
                    <div class="alert alert-info mb-0">
                        Функция загрузки чтений будет реализована в следующей версии.
                    </div>
                </td>
            </tr>
        `;
        document.getElementById('readings-loading').style.display = 'none';
    }, 500);
}

/**
 * Load buttons
 */
function loadButtons() {
    console.log('Loading buttons...');
    document.getElementById('buttons-loading').style.display = 'block';
    fetch('/api/buttons')
        .then(response => response.json())
        .then(data => {
            const buttonList = document.getElementById('button-list');
            buttonList.innerHTML = '';

            if (data.length === 0) {
                buttonList.innerHTML = `
                    <div class="col-12">
                        <div class="alert alert-info">
                            Кнопки бота не найдены. Добавьте первую кнопку с помощью кнопки "Добавить кнопку".
                        </div>
                    </div>
                `;
                return;
            }

            data.forEach(button => {
                const card = document.createElement('div');
                card.className = 'col-md-4 mb-4';
                card.innerHTML = `
                    <div class="card h-100">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h5 class="mb-0">${button.button_id}</h5>
                            <button class="btn btn-primary btn-sm edit-button-btn" data-id="${button.button_id}">
                                Редактировать
                            </button>
                        </div>
                        <div class="card-body">
                            <p><strong>Текст:</strong> ${button.text}</p>
                            <p><strong>Категория:</strong> ${button.category}</p>
                            <p><strong>Описание:</strong> ${button.description || 'Нет описания'}</p>
                            <p><strong>Видимость:</strong> ${button.is_visible ? 'Видимая' : 'Скрытая'}</p>
                        </div>
                    </div>
                `;
                buttonList.appendChild(card);
            });

            // Add event listeners for edit buttons
            document.querySelectorAll('.edit-button-btn').forEach(button => {
                button.addEventListener('click', function() {
                    const buttonId = this.dataset.id;
                    openEditButtonModal(buttonId);
                });
            });
        })
        .catch(error => {
            document.getElementById('button-list').innerHTML = `
                <div class="col-12">
                    <div class="alert alert-danger">
                        Ошибка при загрузке кнопок: ${error.message}
                    </div>
                </div>
            `;
        })
        .finally(() => {
            document.getElementById('buttons-loading').style.display = 'none';
        });
}

/**
 * Load statistics
 */
function loadStatistics() {
    console.log('Loading statistics...');
    // This function will be implemented in the future
    document.getElementById('statistics-loading').style.display = 'block';
    setTimeout(() => {
        document.getElementById('statistics-content').innerHTML = `
            <div class="col-12">
                <div class="alert alert-info">
                    Функция загрузки статистики будет реализована в следующей версии.
                </div>
            </div>
        `;
        document.getElementById('statistics-loading').style.display = 'none';
    }, 500);
}

/**
 * Open the edit prompt modal
 * @param {string} promptId - The ID of the prompt to edit
 */
function openEditPromptModal(promptId) {
    fetch(`/api/openai-prompt/${promptId}`, {
        headers: {
            'X-API-Key': API_KEY
        }
    })
        .then(response => response.json())
        .then(data => {
            document.getElementById('edit-prompt-id').value = data.prompt_id;
            document.getElementById('edit-prompt-id-display').value = data.prompt_id;
            document.getElementById('edit-system-prompt').value = data.system_prompt || '';
            document.getElementById('edit-user-prompt-template').value = data.user_prompt_template;
            document.getElementById('edit-max-tokens').value = data.max_tokens;
            document.getElementById('edit-temperature').value = data.temperature;

            const modal = new bootstrap.Modal(document.getElementById('editPromptModal'));
            modal.show();
        })
        .catch(error => {
            alert(`Ошибка при загрузке промпта: ${error.message}`);
        });
}

/**
 * Save prompt
 */
function savePrompt() {
    const promptId = document.getElementById('edit-prompt-id').value;
    const systemPrompt = document.getElementById('edit-system-prompt').value;
    const userPromptTemplate = document.getElementById('edit-user-prompt-template').value;
    const maxTokens = parseInt(document.getElementById('edit-max-tokens').value);
    const temperature = parseFloat(document.getElementById('edit-temperature').value);

    // Validate required fields
    if (!userPromptTemplate) {
        alert('Пожалуйста, заполните шаблон пользовательского промпта');
        return;
    }

    // Validate numeric fields
    if (isNaN(maxTokens) || maxTokens <= 0) {
        alert('Максимальное количество токенов должно быть положительным числом');
        return;
    }

    if (isNaN(temperature) || temperature < 0 || temperature > 2) {
        alert('Температура должна быть числом от 0 до 2');
        return;
    }

    // Prepare data for API
    const promptData = {
        system_prompt: systemPrompt || null,
        user_prompt_template: userPromptTemplate,
        max_tokens: maxTokens,
        temperature: temperature
    };

    fetch(`/api/openai-prompt/${promptId}`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'X-API-Key': API_KEY
        },
        body: JSON.stringify(promptData)
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('editPromptModal'));
                modal.hide();
                loadOpenAIPrompts();
            } else {
                alert(`Ошибка при сохранении промпта: ${data.detail || 'Неизвестная ошибка'}`);
            }
        })
        .catch(error => {
            alert(`Ошибка при сохранении промпта: ${error.message}`);
        });
}

/**
 * Open the edit button modal
 * @param {string} buttonId - The ID of the button to edit
 */
function openEditButtonModal(buttonId) {
    fetch(`/api/button/${buttonId}`, {
        headers: {
            'X-API-Key': API_KEY
        }
    })
        .then(response => response.json())
        .then(data => {
            document.getElementById('edit-button-id').value = data.button_id;
            document.getElementById('edit-button-id-display').value = data.button_id;
            document.getElementById('edit-button-text').value = data.text;
            document.getElementById('edit-button-category').value = data.category;
            document.getElementById('edit-button-description').value = data.description || '';
            document.getElementById('edit-button-visible').checked = data.is_visible;

            const modal = new bootstrap.Modal(document.getElementById('editButtonModal'));
            modal.show();
        })
        .catch(error => {
            alert(`Ошибка при загрузке кнопки: ${error.message}`);
        });
}

/**
 * Save button
 */
function saveButton() {
    const buttonId = document.getElementById('edit-button-id').value;
    const text = document.getElementById('edit-button-text').value;
    const category = document.getElementById('edit-button-category').value;
    const description = document.getElementById('edit-button-description').value;
    const isVisible = document.getElementById('edit-button-visible').checked;

    // Validate required fields
    if (!text) {
        alert('Пожалуйста, заполните текст кнопки');
        return;
    }

    // Prepare data for API
    const buttonData = {
        text: text,
        category: category || null,
        description: description || null,
        is_visible: isVisible
    };

    fetch(`/api/button/${buttonId}`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'X-API-Key': API_KEY
        },
        body: JSON.stringify(buttonData)
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('editButtonModal'));
                modal.hide();
                loadButtons();
            } else {
                alert(`Ошибка при сохранении кнопки: ${data.detail || 'Неизвестная ошибка'}`);
            }
        })
        .catch(error => {
            alert(`Ошибка при сохранении кнопки: ${error.message}`);
        });
}

/**
 * Load tarot cards
 */
function loadTarotCards() {
    document.getElementById('cards-loading').style.display = 'block';
    fetch('/api/cards')
        .then(response => response.json())
        .then(data => {
            const cardList = document.getElementById('card-list');
            cardList.innerHTML = '';

            // Ensure data is an array
            if (!Array.isArray(data)) {
                console.error('Expected array but got:', data);
                cardList.innerHTML = `
                    <div class="col-12">
                        <div class="alert alert-danger">
                            Ошибка при загрузке карт: данные не являются массивом
                        </div>
                    </div>
                `;
                return;
            }

            if (data.length === 0) {
                cardList.innerHTML = `
                    <div class="col-12">
                        <div class="alert alert-info">
                            Карты Таро не найдены.
                        </div>
                    </div>
                `;
                return;
            }

            data.forEach(card => {
                const cardElement = document.createElement('div');
                cardElement.className = 'col-md-4 mb-4';
                cardElement.innerHTML = `
                    <div class="card h-100">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h5 class="mb-0">${card.name}</h5>
                            <button class="btn btn-primary btn-sm edit-card-btn" data-key="${card.key}">
                                Редактировать
                            </button>
                        </div>
                        <div class="card-body">
                            ${card.image_url ? `<img src="${card.image_url}" alt="${card.name}" class="img-fluid mb-3 mx-auto d-block" style="max-height: 200px;">` : ''}
                            <h6>Описание:</h6>
                            <p class="card-text" style="white-space: pre-wrap;">${card.description}</p>
                            <h6>Прямое значение:</h6>
                            <p class="card-text" style="white-space: pre-wrap;">${card.upright_meaning}</p>
                            <h6>Перевернутое значение:</h6>
                            <p class="card-text" style="white-space: pre-wrap;">${card.reversed_meaning}</p>
                        </div>
                    </div>
                `;
                cardList.appendChild(cardElement);
            });

            // Add event listeners for edit buttons
            document.querySelectorAll('.edit-card-btn').forEach(button => {
                button.addEventListener('click', function() {
                    const key = this.dataset.key;
                    openEditCardModal(key);
                });
            });
        })
        .catch(error => {
            document.getElementById('card-list').innerHTML = `
                <div class="col-12">
                    <div class="alert alert-danger">
                        Ошибка при загрузке карт: ${error.message}
                    </div>
                </div>
            `;
        })
        .finally(() => {
            document.getElementById('cards-loading').style.display = 'none';
        });
}

/**
 * Open the edit card modal
 * @param {string} key - The key of the card to edit
 */
function openEditCardModal(key) {
    fetch(`/api/card/${key}`, {
        headers: {
            'X-API-Key': API_KEY
        }
    })
        .then(response => response.json())
        .then(data => {
            document.getElementById('edit-card-key').value = data.key;
            document.getElementById('edit-card-key-display').value = data.key;
            document.getElementById('edit-card-name').value = data.name;
            document.getElementById('edit-card-description').value = data.description;
            document.getElementById('edit-card-upright').value = data.upright_meaning;
            document.getElementById('edit-card-reversed').value = data.reversed_meaning;
            document.getElementById('edit-card-image').value = data.image_url || '';

            const modal = new bootstrap.Modal(document.getElementById('editCardModal'));
            modal.show();
        })
        .catch(error => {
            alert(`Ошибка при загрузке карты: ${error.message}`);
        });
}

/**
 * Save the edited card
 */
function saveCard() {
    const key = document.getElementById('edit-card-key').value;
    const name = document.getElementById('edit-card-name').value;
    const description = document.getElementById('edit-card-description').value;
    const upright_meaning = document.getElementById('edit-card-upright').value;
    const reversed_meaning = document.getElementById('edit-card-reversed').value;
    const image_url = document.getElementById('edit-card-image').value;

    // Validate required fields
    if (!name || !description || !upright_meaning || !reversed_meaning) {
        alert('Пожалуйста, заполните все обязательные поля');
        return;
    }

    // Prepare data for API
    const cardData = {
        key: key,
        name: name,
        description: description,
        upright_meaning: upright_meaning,
        reversed_meaning: reversed_meaning,
        image_url: image_url || null
    };

    fetch(`/api/card/${key}`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'X-API-Key': API_KEY
        },
        body: JSON.stringify(cardData)
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('editCardModal'));
                modal.hide();
                loadTarotCards();
            } else {
                alert(`Ошибка при сохранении карты: ${data.detail || 'Неизвестная ошибка'}`);
            }
        })
        .catch(error => {
            alert(`Ошибка при сохранении карты: ${error.message}`);
        });
}
