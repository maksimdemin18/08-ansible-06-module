# Домашнее задание 6. Создание собственных модулей

**Выполнил:** Дёмин Максим Сергеевич, [@maxihomademon](https://github.com/maxihomademon).

В работе подготовил модуль Ansible для создания текстового файла, добавил его в коллекцию и сделал роль для вызова модуля. Проверил отдельный модуль, повторное выполнение playbook и использование коллекции после установки из локального архива. Выполнял основную часть задания.

## Ссылки на решение

- [Исходники коллекции](.).
- [Описание и инструкция по использованию](README.md).
- [Модуль my_own_module](plugins/modules/my_own_module.py).
- [Роль create_file](roles/create_file).
- [Установочный архив версии 1.0.0](artifacts/my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz).
- [Контрольная сумма архива](artifacts/SHA256SUMS).
- [Версия с тегом 1.0.0](https://github.com/maxihomademon/08-ansible-06-module/tree/1.0.0).

## 1. Подготовка окружения

Для выполнения использовал свой компьютер с Ubuntu. Рабочие файлы разместил в каталоге `~/ansible-module-hw`. Команды выполнял в терминале zsh. Проверки проводил на `localhost` с локальным подключением.

| Компонент | Версия |
| --- | --- |
| ОС | Ubuntu 26.04.1 LTS |
| Python | 3.14.4 |
| Ansible Core | 2.20.12 |
| Jinja | 3.1.6 |
| PyYAML | 6.0.4 |
| Коллекция | 1.0.0 |

Склонировал исходники Ansible с тегом `v2.20.12`, создал виртуальное окружение и установил зависимости:

```bash
git clone --depth 1 --branch v2.20.12 https://github.com/ansible/ansible.git ansible
cd ansible
python3 -m venv venv
. venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install --no-deps .
. hacking/env-setup -q
ansible --version
```

После первоначальной настройки вышел из окружения командой `deactivate`, затем повторно активировал его и выполнил `hacking/env-setup`. Версии ОС, Python и Ansible проверил отдельными командами.

![Версии операционной системы, Python и Ansible](<docs/screenshots/003(1).png>)

<details>
<summary>Клонирование Ansible и подготовка виртуального окружения</summary>

![Клонирование исходников и создание venv](<docs/screenshots/001(1).png>)

![Установка Ansible и повторная активация окружения](<docs/screenshots/002(1).png>)

</details>

## 2. Подготовка собственного модуля — пункты 1–3

Файл модуля разместил в `module_dev/library/my_own_module.py`. Для первоначальной проверки рядом подготовил файл параметров `args.json` и playbook `single_task.yml`. Синтаксис Python проверил командой:

```bash
python -m py_compile library/my_own_module.py
```

Модуль принимает два обязательных параметра:

| Параметр | Назначение |
| --- | --- |
| `path` | Абсолютный путь к файлу на управляемом узле |
| `content` | Текст, который нужно записать в файл |

Перед записью модуль читает существующий файл и сравнивает его содержимое с переданным текстом в UTF-8. Если файла нет или данные отличаются, выполняется запись и возвращается `changed: true`. При совпадении содержимого модуль возвращает `changed: false`.

Для записи используется временный файл и `AnsibleModule.atomic_move`. Родительский каталог должен существовать. Каталог или символическая ссылка в качестве целевого файла не принимаются. В коде предусмотрена поддержка `check mode`: модуль определяет необходимость изменения без записи на диск.

<details>
<summary>Файлы для первоначальной проверки и параметры модуля</summary>

![Подготовка файлов и проверка синтаксиса Python](<docs/screenshots/004(1).png>)

![Параметры прямого запуска модуля](<docs/screenshots/005(1).png>)

</details>

## 3. Локальный запуск модуля — пункт 4

В `args.json` указал путь `/tmp/my_own_module_local.txt` и две строки текста. Параметры передал внутри объекта `ANSIBLE_MODULE_ARGS`. Затем запустил модуль напрямую из каталога `module_dev`:

```bash
python library/my_own_module.py args.json | python -m json.tool --no-ensure-ascii
cat /tmp/my_own_module_local.txt
```

Модуль вернул `changed: true`. Командой `cat` проверил, что в файле записаны обе переданные строки:

```text
Привет, Ansible!
Файл создан собственным модулем.
```

![Пункт 4. Прямой запуск модуля и содержимое созданного файла](<docs/screenshots/006(1).png>)

## 4. Playbook и проверка идемпотентности — пункты 5–6

Подготовил playbook с одной задачей. Он вызывает `my_own_module`, создаёт `/tmp/my_own_module_playbook.txt` и записывает заданный текст. Для локального подключения указал `connection: local`, сбор фактов отключил. В качестве интерпретатора использовал `ansible_playbook_python`.

Из каталога `module_dev` два раза выполнил одну и ту же команду:

```bash
ANSIBLE_LIBRARY="$PWD/library" ansible-playbook -i localhost, single_task.yml
ANSIBLE_LIBRARY="$PWD/library" ansible-playbook -i localhost, single_task.yml
```

Перед первым запуском удалил демонстрационный файл, оставшийся от предыдущих попыток. Между двумя проверяемыми запусками файл не удалял и параметры не менял.

| Запуск | `ok` | `changed` | `unreachable` | `failed` |
| --- | ---: | ---: | ---: | ---: |
| Первый | 1 | 1 | 0 | 0 |
| Повторный | 1 | 0 | 0 | 0 |

Первый запуск создал файл. При повторном запуске содержимое уже совпадало с заданным, поэтому изменений не было. Это подтверждает идемпотентность модуля для проверенного сценария.

![Пункты 5–6. Playbook, два запуска и проверка содержимого](<docs/screenshots/007(1).png>)

## 5. Коллекция и роль — пункты 7–11

После проверки отдельного модуля вышел из виртуального окружения. Для дальнейших команд Ansible снова активировал его и инициализировал коллекцию:

```bash
ansible-galaxy collection init my_own_namespace.yandex_cloud_elk
```

Модуль перенёс в `plugins/modules/my_own_module.py`. В коллекцию добавил роль `create_file`, примеры playbook и локальный inventory. В задаче роли модуль вызывается по полному имени:

```yaml
---
- name: Create a text file using my own module
  my_own_namespace.yandex_cloud_elk.my_own_module:
    path: "{{ create_file_path }}"
    content: "{{ create_file_content }}"
```

В `roles/create_file/defaults/main.yml` указал значения по умолчанию для обоих параметров:

```yaml
---
create_file_path: /tmp/my_own_module_role.txt
create_file_content: |
  Привет, Ansible!
  Этот файл создан ролью из моей коллекции.
```

Для вызова роли подготовил [playbooks/site.yml](playbooks/site.yml). Отдельно сохранил [playbooks/single_task.yml](playbooks/single_task.yml) с прямым вызовом модуля из установленной коллекции.

## 6. Метаданные и сборка — пункты 12–14

В `galaxy.yml` указал название коллекции, версию `1.0.0`, автора, лицензию `GPL-3.0-or-later` и ссылки на свой репозиторий. Через `build_ignore` исключил из установочного пакета отчёт, скриншоты, тесты, виртуальные окружения и уже собранные архивы.

При первоначальном копировании команда `cp` запрашивала подтверждение замены файлов. Часть файлов осталась от шаблона, поэтому затем явно исправил `galaxy.yml` и `meta/runtime.yml`, а также обновил ссылки в документации.

![Заполненный galaxy.yml с метаданными коллекции](<docs/screenshots/008(1).png>)

Архив собрал из корня коллекции:

```bash
ansible-galaxy collection build --output-path artifacts --force
```

Параметр `--force` использовал для повторной сборки, поскольку файл с таким именем уже существовал. Получил `my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz`. Контрольная сумма находится в `artifacts/SHA256SUMS`.

Для дальнейшей проверки создал отдельный каталог `collection_check`, перенёс туда архив, inventory и два playbook. Это позволило проверить использование установленной коллекции из отдельного рабочего каталога.

## 7. Установка локального архива — пункт 15

Из каталога `collection_check` установил коллекцию в `./collections`. Путь поиска задал явно:

```bash
export ANSIBLE_COLLECTIONS_PATH="$PWD/collections"
ansible-galaxy collection install \
  ./my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz \
  -p ./collections --offline
ansible-galaxy collection list -p ./collections
```

В списке установленных коллекций появилась `my_own_namespace.yandex_cloud_elk` версии `1.0.0`. На следующем скриншоте показана именно проверка списка после установки.

![Пункт 15. Проверка установленной коллекции и её версии](<docs/screenshots/009(1).png>)

Для дополнительного снимка повторил установку с `--force`, поскольку версия `1.0.0` уже находилась в выбранном каталоге.

![Пункт 15. Установка коллекции из локального архива](docs/screenshots/013.png)

## 8. Запуск после установки — пункт 16

Сначала проверил, откуда Ansible загружает модуль:

```bash
ansible-doc -F my_own_namespace.yandex_cloud_elk
```

В выводе указан каталог установленной коллекции внутри `collection_check/collections/ansible_collections/my_own_namespace/yandex_cloud_elk/plugins/modules`.

![Путь к модулю из установленной коллекции](<docs/screenshots/010(1).png>)

Затем два раза запустил playbook с прямым вызовом модуля:

```bash
ansible-playbook -i inventory.yml single_task.yml
ansible-playbook -i inventory.yml single_task.yml
cat /tmp/my_own_module_installed.txt
```

Первый запуск завершился с `changed=1`, повторный — с `changed=0`. В обоих случаях `failed=0` и `unreachable=0`. Содержимое файла соответствует тексту из playbook.

![Пункт 16. Проверка установленного модуля](<docs/screenshots/011(1).png>)

После этого аналогично проверил роль:

```bash
ansible-playbook -i inventory.yml site.yml
ansible-playbook -i inventory.yml site.yml
cat /tmp/my_own_module_role.txt
```

Роль также показала `changed=1` при первом запуске и `changed=0` при повторном. Ошибок выполнения и подключения не было. В созданном файле записан текст из значений по умолчанию роли.

![Пункт 16. Проверка роли из установленной коллекции](<docs/screenshots/012(1).png>)

Во время выполнения команд выводилось предупреждение `cryptography` об устаревшем DSA; показанные проверки завершились успешно.

## Результат

Основную часть задания выполнил. Модуль создаёт текстовый файл по переданному пути и изменяет его содержимое только при необходимости. Проверил его отдельный запуск, идемпотентность через playbook, а затем вызов модуля и роли из установленной коллекции.

Роль содержит одну задачу и значения по умолчанию для всех параметров модуля. В репозитории размещены исходники, документация, скриншоты и установочный архив версии `1.0.0`.

Необязательную часть с созданием виртуальных машин в Yandex Cloud и развёртыванием стека Observability не выполнял.

## Источники

- [Условие задания Netology](https://github.com/netology-code/mnt-homeworks/tree/MNT-video/08-ansible-06-module).
- [Разработка модулей Ansible](https://docs.ansible.com/projects/ansible/latest/dev_guide/developing_modules_general.html).
- [Метаданные коллекции](https://docs.ansible.com/projects/ansible/latest/dev_guide/collections_galaxy_meta.html).
- [Сборка и распространение коллекций](https://docs.ansible.com/projects/ansible/latest/dev_guide/developing_collections_distributing.html).
- [Установка коллекций](https://docs.ansible.com/projects/ansible/latest/collections_guide/collections_installing.html).
