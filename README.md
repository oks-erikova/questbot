# QuestBot

Телеграм-бот для квест-игры.

## Запуск локально

1. Клонировать репозиторий:

```bash
git clone https://github.com/USER/QuestBot.git
cd QuestBot
```

2. Создать и активировать виртуальное окружение (пример для Windows PowerShell):

```bash
python -m venv .venv
.venv\Scripts\activate
```

3. Установить зависимости:

```bash
pip install -r requirements.txt
```

4. Создать файл `.env` на основе `.env.example` и заполнить токены.

5. Запустить бота:

```bash
python -m app.main
```