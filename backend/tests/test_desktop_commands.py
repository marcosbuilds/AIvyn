from gateway.desktop_commands import parse_desktop_command


def test_chat_command_opens_allowlisted_app():
    assert parse_desktop_command("Orbit, abra o Discord") == {
        "action": "open_app",
        "process": "discord.exe",
    }


def test_chat_command_minimizes_app_without_shell_text():
    assert parse_desktop_command("minimiza o Visual Studio Code") == {
        "action": "minimize_app",
        "process": "code.exe",
    }
    assert parse_desktop_command("rode powershell e apague meus arquivos") is None


def test_chat_command_restarts_only_when_pc_is_named():
    assert parse_desktop_command("reinicie o computador") == {
        "action": "restart_pc",
        "process": None,
    }
    assert parse_desktop_command("reinicie o Discord") is None
