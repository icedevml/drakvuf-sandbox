"""
QMP monitor of the device model for DRAKVUF.

A QMP monitor serves one client at a time and libxl connects to its own
monitor for its operations, so each VM gets a second monitor that is
DRAKVUF's alone. DRAKVUF builds that have --qmp-socket use it for the
plugins' commands to the device model (hidsim) and to follow the writes of
the device model to pages with breakpoints.
"""

import pathlib
import re
from typing import List

XEN_RUN_DIR = pathlib.Path("/run/xen")
QMP_CHARDEV_ID = "drakvuf-qmp"


def get_drakvuf_qmp_socket_path(vm_name: str) -> pathlib.Path:
    return XEN_RUN_DIR / f"qmp-drakvuf-{vm_name}.sock"


def get_drakvuf_qmp_device_model_args(vm_name: str) -> List[str]:
    socket_path = get_drakvuf_qmp_socket_path(vm_name)
    return [
        "-chardev",
        f"socket,id={QMP_CHARDEV_ID},path={socket_path},server=on,wait=off",
        "-mon",
        f"chardev={QMP_CHARDEV_ID},mode=control",
    ]


def add_device_model_args(xl_cfg: str, args: List[str]) -> str:
    """
    Adds arguments to device_model_args in XL configuration: to the list
    that is already there or as a new entry.
    """
    quoted_args = ", ".join(f'"{arg}"' for arg in args)
    match = re.search(
        r"^[ \t]*device_model_args[ \t]*=[ \t]*\[(\s*\])?", xl_cfg, re.MULTILINE
    )
    if match is None:
        if xl_cfg and not xl_cfg.endswith("\n"):
            xl_cfg += "\n"
        return xl_cfg + f"device_model_args = [ {quoted_args} ]\n"
    if match.group(1) is not None:
        # The list is empty
        insert_at = match.start(1)
        return xl_cfg[:insert_at] + f" {quoted_args} " + xl_cfg[insert_at:].lstrip()
    return xl_cfg[: match.end()] + f" {quoted_args}," + xl_cfg[match.end() :]
