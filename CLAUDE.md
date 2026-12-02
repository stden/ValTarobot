# CLAUDE Usage Notes

## Codev Methodology

Этот проект использует методологию Codev (Context-Driven Development) для структурированной разработки.

### Активный протокол
- **Протокол**: SPIDER-SOLO (вариант для одного агента)
- **Расположение**: [codev/protocols/spider-solo/protocol.md](codev/protocols/spider-solo/protocol.md)

### Структура директорий
- **Спецификации**: [codev/specs/](codev/specs/) - технические требования к функциям
- **Планы**: [codev/plans/](codev/plans/) - планы реализации
- **Ревью**: [codev/reviews/](codev/reviews/) - анализ выполненной работы и уроки
- **Ресурсы**: [codev/resources/](codev/resources/) - справочные материалы

### Процесс разработки (IDE Loop)
1. **Specification** → **Plan** → **IDE Loop** → **Review**
2. IDE Loop состоит из трёх фаз:
   - **I**mplement (Реализация): написание кода
   - **D**efend (Защита): написание тестов
   - **E**valuate (Оценка): проверка требований
3. Каждая стадия = один pull request
4. Фазы могут иметь несколько коммитов в рамках PR

### Именование файлов
Используйте формат `####-descriptive-name.md` (например, `0001-telegram-bot-rust-migration.md`)

Подробности см. в [codev/protocols/spider-solo/protocol.md](codev/protocols/spider-solo/protocol.md)

---

## Принципы разработки проекта ValTarobot

- **DRY (Don't Repeat Yourself)**: избегаем дублирования кода, знаний и логики; каждое знание фиксируем в одном источнике.
- **Гибкость и модульность**: проектируем компоненты так, чтобы их можно было развивать и заменять; используем слабую связанность и чёткие интерфейсы.
- **Контрактное программирование**: описываем ожидания и ответственность модулей через пред- и постусловия, тесты и ревью.
