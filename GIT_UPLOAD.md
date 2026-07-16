# Публикация проекта в Git

## 1. Создайте пустой репозиторий

На GitHub или GitLab создайте новый **приватный** репозиторий, например `promzakaz-diploma`.
Не добавляйте README, `.gitignore` и лицензию на сайте — эти файлы уже есть в проекте.

## 2. Выполните команды в cmd

```bat
cd F:\Project\promzakaz_app
git init
git add .
git commit -m "Add PromZakaz diploma project"
git branch -M main
git remote add origin <URL_РЕПОЗИТОРИЯ>
git push -u origin main
```

Пример URL для GitHub:

```text
https://github.com/USERNAME/promzakaz-diploma.git
```

Пример URL для GitLab:

```text
https://gitlab.com/USERNAME/promzakaz-diploma.git
```

## 3. Последующие обновления

```bat
git add .
git commit -m "Update diploma and project"
git push
```

## Проверка перед отправкой

```bat
git status
git log --oneline -5
```

Файлы `.venv`, `.env`, локальная база данных, кэш Python и служебные файлы исключены через `.gitignore`.
