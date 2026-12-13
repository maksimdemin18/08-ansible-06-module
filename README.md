# my_own_namespace.yandex_cloud_elk

Учебная коллекция Ansible для домашнего задания «Создание собственных модулей».
Автор: Дёмин Максим Сергеевич, [@maxihomademon](https://github.com/maksimdemin18).

**[Отчёт по выполнению — HOMEWORK.md](HOMEWORK.md)**

В коллекцию входят модуль `my_own_module` и роль `create_file`.
Модуль создаёт текстовый файл по указанному пути и обновляет его содержимое,
если оно отличается от переданного текста. Повторный запуск с теми же
параметрами возвращает `changed: false`.

Выполнена основная часть задания. Название коллекции взято из условия;
модулей для создания инфраструктуры Yandex Cloud в этой версии нет.

## Состав

| Файл | Назначение |
| --- | --- |
| `galaxy.yml` | Метаданные коллекции и версия 1.0.0 |
| `plugins/modules/my_own_module.py` | Собственный модуль |
| `roles/create_file/` | Роль с одной задачей и defaults обоих параметров |
| `examples/args.json` | Параметры прямого запуска модуля |
| `examples/standalone.yml` | Playbook для проверки отдельного модуля |
| `playbooks/single_task.yml` | Прямой вызов модуля из установленной коллекции |
| `playbooks/site.yml` | Вызов роли из коллекции |
| `playbooks/inventory.yml` | Inventory для localhost |
| `artifacts/` | Установочный архив коллекции и SHA256 |
| `docs/screenshots/` | Скриншоты выполнения на учебном компьютере |
| `tests/test_module.py` | Дополнительные автоматические проверки модуля |

## Окружение

Проверки, представленные в отчёте, выполнены на Ubuntu 26.04.1 LTS,
Python 3.14.4 и Ansible Core 2.20.12. Использовано локальное подключение
к `localhost`. В inventory указан Python из окружения, которым запущен Ansible.

Для воспроизведения команд достаточно подготовить окружение из корня репозитория:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Ansible Core 2.20 поддерживает Python 3.12–3.14 на управляющем узле.
Подготовка Ansible из исходников через `hacking/env-setup`, как в задании,
описана в [отчёте](HOMEWORK.md).

## Установка и запуск

Проверка контрольной суммы:

```bash
cd artifacts
sha256sum -c SHA256SUMS
cd ..
```

Установка из локального архива:

```bash
export ANSIBLE_COLLECTIONS_PATH="$PWD/collections"

ansible-galaxy collection install \
  artifacts/my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz \
  -p ./collections --offline

ansible-galaxy collection list -p ./collections
```

Запуск роли:

```bash
ansible-playbook -i playbooks/inventory.yml playbooks/site.yml
ansible-playbook -i playbooks/inventory.yml playbooks/site.yml
cat /tmp/my_own_module_role.txt
```

Если файла ещё нет, первый запуск покажет `changed=1`, повторный — `changed=0`.
Playbook для прямого вызова установленного модуля:

```bash
ansible-playbook -i playbooks/inventory.yml playbooks/single_task.yml
```

## Параметры модуля

| Параметр | Тип | Обязательный | Описание |
| --- | --- | --- | --- |
| `path` | `path` | Да | Абсолютный путь к файлу на управляемом узле |
| `content` | `str` | Да | Текст для записи в кодировке UTF-8 |

Родительский каталог должен существовать. Целью может быть обычный файл
или ещё не существующий путь к файлу. Каталоги и символические ссылки
в качестве цели не поддерживаются.

Пустая строка в `content` создаёт пустой файл или очищает существующий.
Перевод строки автоматически не добавляется. При совпадении содержимого
модуль не перезаписывает файл.

Пример:

```yaml
---
- name: Create a text file
  hosts: all
  gather_facts: false
  tasks:
    - name: Write the requested content
      my_own_namespace.yandex_cloud_elk.my_own_module:
        path: /tmp/example.txt
        content: |
          Привет, Ansible!
          Файл создан собственным модулем.
```

Для записи модуль использует временный файл и `AnsibleModule.atomic_move`.
Поддерживается check mode: модуль сообщает, потребуется ли изменение,
но не записывает файл. Основные поля результата — `changed` и `path`.

## Роль create_file

Роль содержит одну задачу, которая вызывает модуль по полному имени.
Для обоих параметров предусмотрены значения по умолчанию:

```yaml
create_file_path: /tmp/my_own_module_role.txt
create_file_content: |
  Привет, Ansible!
  Этот файл создан ролью из моей коллекции.
```

Параметры можно переопределить в playbook:

```yaml
---
- name: Create a text file using a role
  hosts: all
  gather_facts: false
  roles:
    - role: my_own_namespace.yandex_cloud_elk.create_file
      vars:
        create_file_path: /tmp/example.txt
        create_file_content: |
          Пример вызова роли из коллекции.
```

Для удалённого узла нужно указать его адрес и пользователя в inventory.
Показанные в отчёте запуски выполнены локально; отдельной проверки по SSH
в отчёте нет.

## Сборка

Из корня коллекции:

```bash
mkdir -p artifacts
ansible-galaxy collection build --output-path artifacts --force
cd artifacts
sha256sum my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz > SHA256SUMS
sha256sum -c SHA256SUMS
```

Исключения `build_ignore` оставляют отчёт, изображения, тесты, виртуальные
окружения и готовые архивы вне установочного пакета.

## Дополнительные проверки

В репозитории есть автоматические проверки создания и обновления файла,
повторного запуска, пустого текста, UTF-8, check mode, ошибочных путей
и сохранения прав существующего файла. Их можно запустить так:

```bash
python -m unittest discover -s tests -v
```

В отчёте приведены результаты ручных проверок на моём учебном компьютере.

## Лицензия и источники

GPL-3.0-or-later. Текст лицензии: [LICENSE](LICENSE).

- [Условие задания](https://github.com/netology-code/mnt-homeworks/tree/MNT-video/08-ansible-06-module).
- [Разработка модулей Ansible](https://docs.ansible.com/projects/ansible/latest/dev_guide/developing_modules_general.html).
- [Метаданные коллекции](https://docs.ansible.com/projects/ansible/latest/dev_guide/collections_galaxy_meta.html).
- [Сборка коллекции](https://docs.ansible.com/projects/ansible/latest/dev_guide/developing_collections_distributing.html).
- [Установка коллекции](https://docs.ansible.com/projects/ansible/latest/collections_guide/collections_installing.html).
- [Поддерживаемые версии Python](https://docs.ansible.com/projects/ansible/latest/reference_appendices/release_and_maintenance.html).
