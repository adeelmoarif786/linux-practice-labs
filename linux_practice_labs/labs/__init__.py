"""Registered labs, in teaching order."""

from __future__ import annotations

from linux_practice_labs.labs.base import Lab
from linux_practice_labs.labs.files import FilesLab
from linux_practice_labs.labs.users import UsersLab
from linux_practice_labs.labs.permissions import PermissionsLab
from linux_practice_labs.labs.sudoers import SudoLab
from linux_practice_labs.labs.storage import StorageLab
from linux_practice_labs.labs.networking import NetworkingLab


LABS: list[Lab] = [
    FilesLab(),
    UsersLab(),
    PermissionsLab(),
    SudoLab(),
    StorageLab(),
    NetworkingLab(),
]


def get_lab(lab_id: str) -> Lab | None:
    for lab in LABS:
        if lab.id == lab_id:
            return lab
    return None


def lab_ids() -> list[str]:
    return [lab.id for lab in LABS]
