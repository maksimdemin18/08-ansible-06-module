#!/usr/bin/python
# Copyright: (c) 2026, Maksim
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r'''
---
module: my_own_module
short_description: Create a text file with the specified content
version_added: "1.0.0"
description:
  - Creates a file or updates its content when it differs from the requested text.
  - Writes the supplied text as UTF-8 without adding a newline.
options:
  path:
    description:
      - Absolute path to the file on the managed host.
      - The parent directory must already exist.
      - The destination must be a regular file or must not exist.
      - Symbolic links are not supported as destinations.
    required: true
    type: path
  content:
    description:
      - Exact text to write to the file.
      - An empty string creates an empty file or clears an existing file.
    required: true
    type: str
attributes:
  check_mode:
    description: Reports whether the file would change without writing it.
    support: full
author:
  - Maksim (@maxihomademon)
notes:
  - Existing file permissions and ownership are preserved by Ansible's atomic move helper.
  - Permissions for a new file follow the current process umask.
'''

EXAMPLES = r'''
- name: Create a text file
  my_own_namespace.yandex_cloud_elk.my_own_module:
    path: /tmp/example.txt
    content: "Hello from my own module!\n"

- name: Write multiple lines
  my_own_namespace.yandex_cloud_elk.my_own_module:
    path: /tmp/example.txt
    content: |
      First line
      Second line

- name: Create an empty file
  my_own_namespace.yandex_cloud_elk.my_own_module:
    path: /tmp/empty.txt
    content: ""
'''

RETURN = r'''
path:
  description: Absolute path to the managed file.
  type: str
  returned: success
  sample: /tmp/example.txt
'''

import os
import stat
import tempfile

from ansible.module_utils.basic import AnsibleModule


def run_module():
    module = AnsibleModule(
        argument_spec=dict(
            path=dict(type='path', required=True),
            content=dict(type='str', required=True),
        ),
        supports_check_mode=True,
    )

    path = module.params['path']
    if not path or not os.path.isabs(path) or '\x00' in path:
        module.fail_json(msg='path must be an absolute file path without null bytes.')

    if not os.path.isdir(os.path.dirname(path)):
        module.fail_json(msg='The parent directory must exist and be accessible.', path=path)

    try:
        wanted = module.params['content'].encode('utf-8')
    except UnicodeError as exc:
        module.fail_json(msg='content cannot be encoded as UTF-8: {0}'.format(exc), path=path)

    # None distinguishes an absent file from an existing empty file.
    current = None
    try:
        file_stat = os.lstat(path)
    except FileNotFoundError:
        file_stat = None
    except OSError as exc:
        module.fail_json(msg='Cannot inspect the destination: {0}'.format(exc), path=path)

    if file_stat is not None:
        if not stat.S_ISREG(file_stat.st_mode):
            module.fail_json(msg='The destination must be a regular file, not a link or directory.', path=path)
        try:
            with open(path, 'rb') as current_file:
                current = current_file.read()
        except OSError as exc:
            module.fail_json(msg='Cannot read the destination: {0}'.format(exc), path=path)

    result = dict(changed=current != wanted, path=path)
    if not result['changed'] or module.check_mode:
        module.exit_json(**result)

    try:
        with tempfile.NamedTemporaryFile(dir=module.tmpdir, delete=False) as temporary_file:
            module.add_cleanup_file(temporary_file.name)
            temporary_file.write(wanted)
        module.atomic_move(temporary_file.name, path)
    except Exception as exc:
        # atomic_move also raises Exception for expected filesystem errors.
        module.fail_json(msg='Cannot write the destination: {0}'.format(exc), path=path)

    module.exit_json(**result)


def main():
    run_module()


if __name__ == '__main__':
    main()
