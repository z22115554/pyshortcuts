import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


pytestmark = pytest.mark.skipif(sys.platform != 'win32', reason='Windows shortcuts')


@pytest.fixture
def make_link(tmp_path, monkeypatch):
    from pyshortcuts import windows

    folder = tmp_path.as_posix()
    folders = SimpleNamespace(home=folder, desktop=folder, startmenu=folder)
    monkeypatch.setattr(windows, 'get_folders', lambda public: folders)
    # Keep both the shortcuts and any Conda runner inside the test directory.
    monkeypatch.setattr(windows, 'sys', SimpleNamespace(prefix=folder))
    monkeypatch.setattr(windows, 'conda_env', 'test')

    def create(command, **kwargs):
        scut = windows.make_shortcut(command, startmenu=False, **kwargs)
        dest = tmp_path / scut.target
        assert dest.is_file()
        shell = windows.win32com.client.Dispatch('WScript.Shell')
        return scut, shell.CreateShortCut(str(dest))

    return create


def test_executable_with_spaces(tmp_path, make_link):
    app = tmp_path / 'Program Files (x86)' / 'My App.exe'
    app.parent.mkdir()
    app.touch()
    args = 'my-app --name "Two words"'
    scut, link = make_link(f'{app} {args}', executable='')
    assert scut.full_script == app.as_posix()
    assert scut.arguments == args
    assert Path(link.TargetPath) == app
    assert link.Arguments == args


@pytest.mark.parametrize('quoted', [False, True])
def test_python_script_with_spaces(tmp_path, make_link, quoted):
    script = tmp_path / 'First Last' / 'my script.py'
    script.parent.mkdir()
    if not quoted:
        script.touch()
    command = f'"{script}"' if quoted else str(script)
    args = '--title "Two words"'
    scut, link = make_link(f'{command} {args}')
    assert scut.full_script == script.as_posix()
    assert scut.arguments == args
    assert Path(link.TargetPath) == Path(sys.executable)
    assert link.Arguments == f'"{script.as_posix()}" {args}'


def test_conda_runner_with_spaces(tmp_path, make_link):
    (tmp_path / 'conda-meta').mkdir()
    (tmp_path / 'Scripts').mkdir()
    python = tmp_path / 'My Environment' / 'python.exe'
    script = tmp_path / 'my script.py'
    script.touch()
    _, link = make_link(str(script), executable=str(python))
    assert Path(link.TargetPath) == tmp_path / 'Scripts' / 'envrunner-test.bat'
    assert link.Arguments == f'"{python.as_posix()}" "{script.as_posix()}"'
