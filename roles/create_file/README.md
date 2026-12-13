# Роль create_file

Роль вызывает `my_own_namespace.yandex_cloud_elk.my_own_module` одной задачей.
Она создаёт файл или обновляет его содержимое. Если текст совпадает, изменений нет.

## Переменные

| Переменная | Назначение | Значение по умолчанию |
| --- | --- | --- |
| `create_file_path` | Абсолютный путь на управляемом узле | `/tmp/my_own_module_role.txt` |
| `create_file_content` | Текст в UTF-8 | Две строки приветствия из `defaults/main.yml` |

Родительский каталог должен существовать. Символические ссылки не поддерживаются.

## Пример

```yaml
---
- name: Create a text file
  hosts: all
  gather_facts: false
  roles:
    - role: my_own_namespace.yandex_cloud_elk.create_file
      vars:
        create_file_path: /tmp/example.txt
        create_file_content: |
          Пример файла из роли.
```

Для защищённого каталога задайте `become: true` в playbook и настройте sudo на узле.
Зависимостей от других ролей и коллекций нет.
