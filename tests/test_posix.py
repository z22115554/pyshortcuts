import shlex
from types import SimpleNamespace

import pytest

from pyshortcuts import darwin, linux


@pytest.fixture
def folders(tmp_path, monkeypatch):
    directory = tmp_path.as_posix()
    folders = SimpleNamespace(home=directory, desktop=directory, startmenu=directory)
    for writer in (linux, darwin):
        monkeypatch.setattr(writer, 'get_folders', lambda public: folders)
    return tmp_path


def test_linux_exec_paths(folders):
    script = folders / 'my script.py'
    script.touch()
    args = '--title "Two words"'
    scut = linux.make_shortcut(f'{script.as_posix()} {args}', startmenu=False,
                               executable='/My Tools/python')
    lines = (folders / scut.target).read_text().splitlines()
    assert scut.arguments == args
    assert f'Exec="/My Tools/python" "{script.as_posix()}" {args}' in lines


def test_linux_noexe(folders):
    scut = linux.make_shortcut('"/My Tools/$100% app" %f', noexe=True, startmenu=False)
    lines = (folders / scut.target).read_text().splitlines()
    assert r'Exec="/My Tools/\\$100%% app" %f' in lines


@pytest.mark.parametrize('noexe', [True, False])
def test_darwin_command(folders, monkeypatch, noexe):
    commands = []

    def capture(dest, scut, cmd, executable, terminal):
        commands.append(cmd)

    monkeypatch.setattr(darwin, '_build_app_bundle', capture)
    script = "/My Project/O'Brien.py"
    args = '--title "Two words"'
    scut = darwin.make_shortcut(f'"{script}" {args}', noexe=noexe,
                                executable='/My Tools/python')
    assert scut.arguments == args
    expected = [] if noexe else ['/My Tools/python']
    assert shlex.split(commands[0]) == expected + [script, '--title', 'Two words']
