import pathlib
import types

from drakrun.lib import drakvuf_cmdline, qmp_monitor
from drakrun.lib.qmp_monitor import (
    add_device_model_args,
    get_drakvuf_qmp_device_model_args,
)
from drakrun.lib.version_detection import DrakvufVersionInfo

ARGS = get_drakvuf_qmp_device_model_args("vm-1")
QUOTED_ARGS = (
    '"-chardev", '
    '"socket,id=drakvuf-qmp,path=/run/xen/qmp-drakvuf-vm-1.sock,server=on,wait=off", '
    '"-mon", "chardev=drakvuf-qmp,mode=control"'
)


def test_add_device_model_args_new_entry():
    cfg = 'name = "vm-1"\ndevice_model_args_hvm = [ "-audiodev", "none,id=snd0" ]\n'
    assert (
        add_device_model_args(cfg, ARGS)
        == cfg + f"device_model_args = [ {QUOTED_ARGS} ]\n"
    )


def test_add_device_model_args_no_trailing_newline():
    assert (
        add_device_model_args('name = "vm-1"', ARGS)
        == f'name = "vm-1"\ndevice_model_args = [ {QUOTED_ARGS} ]\n'
    )


def test_add_device_model_args_existing_list():
    cfg = 'device_model_args = [ "-trace", "foo" ]\nname = "vm-1"\n'
    assert (
        add_device_model_args(cfg, ARGS)
        == f'device_model_args = [ {QUOTED_ARGS}, "-trace", "foo" ]\nname = "vm-1"\n'
    )


def test_add_device_model_args_existing_multiline_list():
    cfg = 'device_model_args = [\n    "-trace",\n    "foo",\n]\n'
    assert (
        add_device_model_args(cfg, ARGS)
        == f'device_model_args = [ {QUOTED_ARGS},\n    "-trace",\n    "foo",\n]\n'
    )


def test_add_device_model_args_empty_list():
    assert (
        add_device_model_args("device_model_args = []\n", ARGS)
        == f"device_model_args = [ {QUOTED_ARGS} ]\n"
    )


def _drakvuf_cmdline(supports_qmp_socket: bool):
    version_info = DrakvufVersionInfo(
        major=1,
        minor=1,
        build="test",
        supports_shellexec_verb=True,
        supports_clr64=True,
        supports_qmp_socket=supports_qmp_socket,
        debug_build=False,
    )
    vmi_info = types.SimpleNamespace(
        vmi_offsets=types.SimpleNamespace(kpgd=0x1AB000), inject_pid=4, inject_tid=None
    )
    return drakvuf_cmdline.get_base_drakvuf_cmdline(
        "vm-1", "/profile.json", vmi_info=vmi_info, drakvuf_version_info=version_info
    )


def test_drakvuf_cmdline_qmp_socket(tmp_path: pathlib.Path, monkeypatch):
    monkeypatch.setattr(qmp_monitor, "XEN_RUN_DIR", tmp_path)
    socket_path = tmp_path / "qmp-drakvuf-vm-1.sock"

    # The VM has no monitor for DRAKVUF
    assert "--qmp-socket" not in _drakvuf_cmdline(supports_qmp_socket=True)

    socket_path.touch()
    cmdline = _drakvuf_cmdline(supports_qmp_socket=True)
    assert cmdline[cmdline.index("--qmp-socket") + 1] == socket_path.as_posix()

    # DRAKVUF without the option
    assert "--qmp-socket" not in _drakvuf_cmdline(supports_qmp_socket=False)
