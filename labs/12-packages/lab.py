"""Lab: apt, dpkg, local repositories, holds, purge, and broken package recovery."""

from __future__ import annotations

import hashlib
import os
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import CommandError, run, read_text

# Host-specific settings kept in one place for future multi-host portability.
HOST_CONFIG = {
    "target_host": "localhost",
    "apt_sources_dir": Path("/etc/apt/sources.list.d"),
    "etc_dir": Path("/etc"),
    "share_dir": Path("/usr/local/share"),
}


def _build_deb(
    dest_deb: Path,
    name: str,
    version: str,
    description: str,
    files: dict[str, str],
    depends: str = "",
    conffiles: list[str] | None = None,
    postinst: str | None = None,
) -> None:
    with tempfile.TemporaryDirectory(prefix="lpl-deb-") as tmp:
        root = Path(tmp) / "pkg"
        debian = root / "DEBIAN"
        debian.mkdir(parents=True)

        control_lines = [
            f"Package: {name}",
            f"Version: {version}",
            "Section: misc",
            "Priority: optional",
            "Architecture: all",
            "Maintainer: Linux Practice Labs <noreply@localhost>",
        ]
        if depends:
            control_lines.append(f"Depends: {depends}")
        control_lines.append(f"Description: {description}")
        (debian / "control").write_text("\n".join(control_lines) + "\n", encoding="utf-8")

        if conffiles:
            (debian / "conffiles").write_text("\n".join(conffiles) + "\n", encoding="utf-8")

        if postinst:
            pi = debian / "postinst"
            pi.write_text(postinst, encoding="utf-8")
            os.chmod(pi, 0o755)

        for rel_path, content in files.items():
            target = root / rel_path.lstrip("/")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            os.chmod(target, 0o644)

        run(["dpkg-deb", "--root-owner-group", "--build", str(root), str(dest_deb)])
        os.chmod(dest_deb, 0o644)


def _write_packages_index(repo_dir: Path) -> None:
    stanzas: list[str] = []
    for deb in sorted(repo_dir.glob("*.deb")):
        control = run(["dpkg-deb", "-f", str(deb)]).stdout.strip()
        raw = deb.read_bytes()
        md5 = hashlib.md5(raw).hexdigest()
        sha256 = hashlib.sha256(raw).hexdigest()
        stanza = (
            f"{control}\n"
            f"Filename: ./{deb.name}\n"
            f"Size: {len(raw)}\n"
            f"MD5sum: {md5}\n"
            f"SHA256: {sha256}\n"
        )
        stanzas.append(stanza)
    index = repo_dir / "Packages"
    index.write_text("\n".join(stanzas), encoding="utf-8")
    os.chmod(index, 0o644)


def _dpkg_status(pkg: str) -> str:
    res = run(["dpkg-query", "-W", "-f=${Status}", pkg], check=False)
    if res.returncode != 0:
        return ""
    return res.stdout.strip()


def _install_when_unlocked(deb: Path) -> None:
    """Install the seed package, waiting if another process holds the dpkg lock."""
    deadline = time.monotonic() + 600
    announced = False
    while True:
        args = ["dpkg", "-i", str(deb)]
        try:
            run(args, timeout=120)
            return
        except CommandError as exc:
            message = str(exc).lower()
            locked = "lock" in message and (
                "locked by" in message
                or "could not acquire" in message
                or "unable to acquire" in message
                or "resource temporarily unavailable" in message
            )
            if not locked or time.monotonic() >= deadline:
                raise
            if not announced:
                print(
                    "Waiting for another package manager process (such as automatic updates) to finish...",
                    file=sys.stderr,
                    flush=True,
                )
                announced = True
            time.sleep(2)


class PackagesLab(Lab):
    id = "packages"
    title = "Package management with apt and dpkg"
    topic = "packages"
    difficulty = "intermediate"
    summary = "Search, install, inspect, hold, purge, and repair .deb packages using a local APT repository."
    skills = ["apt-install", "dpkg-query", "apt-policy", "apt-hold", "apt-purge", "break-fix"]
    distro_notes = (
        "Ubuntu and Debian use apt and dpkg with .deb packages. RHEL and Fedora use dnf "
        "and rpm (rpm -ql for dpkg -L, rpm -qf for dpkg -S, dnf versionlock for apt-mark hold)."
    )
    scenario = (
        "Your server uses a local internal APT repository for small in-house tools. You need "
        "to find and install a tool package, inspect its files and version, hold it at its "
        "current version, purge a retired package and its config file, and repair a broken "
        "package installation."
    )
    root_reason = (
        "This lab creates a temporary local APT repository, installs and removes lab .deb "
        "packages, and restores the original apt and dpkg state on cleanup."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "search_tag": f"TAG-{mark.upper()}",
            "tool_pkg": f"lpl-tool-{mark}",
            "tool_ver": "1.0-1",
            "lib_pkg": f"lpl-lib-{mark}",
            "purge_pkg": f"lpl-purge-{mark}",
            "broken_pkg": f"lpl-broken-{mark}",
            "etc_subdir": f"lpl-pkg-{mark}",
            "share_subdir": f"lpl-pkg-{mark}",
            "source_file": f"lpl-{mark}.list",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        etc_sub = ctx.var("etc_subdir")
        share_sub = ctx.var("share_subdir")
        tool_pkg = ctx.var("tool_pkg")
        lib_pkg = ctx.var("lib_pkg")
        purge_pkg = ctx.var("purge_pkg")
        broken_pkg = ctx.var("broken_pkg")

        repo_dir = work / "repo"
        incoming_dir = work / "incoming"
        (work / "answers").mkdir()
        repo_dir.mkdir()
        incoming_dir.mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        source_path = HOST_CONFIG["apt_sources_dir"] / ctx.var("source_file")
        etc_root = HOST_CONFIG["etc_dir"] / etc_sub
        share_root = HOST_CONFIG["share_dir"] / share_sub

        # Track cleanup resources before touching the system.
        ctx.track("apt_source", path=str(source_path), list_tag=work.name)
        ctx.track("path", path=str(etc_root))
        ctx.track("path", path=str(share_root))
        for pkg in (broken_pkg, tool_pkg, lib_pkg, purge_pkg):
            ctx.track("apt_package", name=pkg)

        # Build local repo packages: lpl-tool and lpl-lib
        _build_deb(
            repo_dir / f"{tool_pkg}_{ctx.var('tool_ver')}_all.deb",
            name=tool_pkg,
            version=ctx.var("tool_ver"),
            description=f"Lab utility package ({ctx.var('search_tag')})",
            files={
                f"/usr/local/share/{share_sub}/tool.txt": f"tool-data-{mark}\n",
                f"/etc/{etc_sub}/tool.conf": f"TOOL_TAG={mark}\n",
            },
            conffiles=[f"/etc/{etc_sub}/tool.conf"],
        )

        _build_deb(
            repo_dir / f"{lib_pkg}_1.0-1_all.deb",
            name=lib_pkg,
            version="1.0-1",
            description=f"Shared library for lab packages ({mark})",
            files={
                f"/usr/local/share/{share_sub}/lib.txt": f"lib-data-{mark}\n",
            },
        )

        _write_packages_index(repo_dir)

        # Build & pre-install lpl-purge (Task 5)
        purge_deb = incoming_dir / f"{purge_pkg}_1.0-1_all.deb"
        _build_deb(
            purge_deb,
            name=purge_pkg,
            version="1.0-1",
            description=f"Retired package to purge ({mark})",
            files={
                f"/usr/local/share/{share_sub}/purge.txt": f"retired-{mark}\n",
                f"/etc/{etc_sub}/purge.conf": f"RETIRED=yes\n",
            },
            conffiles=[f"/etc/{etc_sub}/purge.conf"],
        )
        _install_when_unlocked(purge_deb)
        purge_deb.unlink()

        # Seed broken service config and incoming .deb for Task 6
        etc_root.mkdir(parents=True, exist_ok=True)
        svc_conf = etc_root / "service.conf"
        svc_conf.write_text("READY=no\n", encoding="utf-8")
        os.chmod(svc_conf, 0o644)

        postinst = (
            "#!/usr/bin/env bash\n"
            "set -e\n"
            f"if ! grep -qx 'READY=yes' /etc/{etc_sub}/service.conf 2>/dev/null; then\n"
            f"  echo 'Error: /etc/{etc_sub}/service.conf must set READY=yes before {broken_pkg} can configure.' >&2\n"
            "  exit 1\n"
            "fi\n"
            "exit 0\n"
        )
        _build_deb(
            incoming_dir / f"{broken_pkg}_1.0-1_all.deb",
            name=broken_pkg,
            version="1.0-1",
            description=f"Incoming app package with dependency and postinst check ({mark})",
            depends=lib_pkg,
            files={
                f"/usr/local/share/{share_sub}/broken.txt": f"broken-fixed-{mark}\n",
            },
            postinst=postinst,
        )

        # Make workspace and repo readable by _apt user.
        chown_student(work, ctx.student)
        os.chmod(work, 0o755)
        os.chmod(repo_dir, 0o755)
        os.chmod(incoming_dir, 0o755)

        # Register local file repo and update ONLY this source list (no network needed).
        source_path.write_text(f"deb [trusted=yes] file://{repo_dir} ./\n", encoding="utf-8")
        os.chmod(source_path, 0o644)
        run(
            [
                "apt-get",
                "update",
                "-o",
                f"Dir::Etc::sourcelist=sources.list.d/{ctx.var('source_file')}",
                "-o",
                "Dir::Etc::sourceparts=-",
                "-o",
                "APT::Get::List-Cleanup=0",
            ]
        )

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        tool_pkg = ctx.var("tool_pkg")
        purge_pkg = ctx.var("purge_pkg")
        broken_pkg = ctx.var("broken_pkg")
        etc_sub = ctx.var("etc_subdir")
        return [
            Task(
                1,
                "Search and install a package from APT",
                (
                    f"Search the local APT repository for the package whose description contains "
                    f"'{ctx.var('search_tag')}' and install it with apt."
                ),
                ["apt-install"],
                "Practise searching packages with apt-cache search and installing with apt-get install.",
                [
                    f"Run: apt-cache search {ctx.var('search_tag')}",
                    f"Then install it with: sudo apt-get install -y {tool_pkg}",
                ],
            ),
            Task(
                2,
                "Inspect package files and ownership with dpkg",
                (
                    f"Use dpkg -L to find the installed path of tool.txt from {tool_pkg}, and "
                    f"use dpkg -S to find which package owns /etc/{etc_sub}/tool.conf. "
                    f"Write the full path of tool.txt on line 1 and the owning package name on "
                    f"line 2 of {work}/answers/dpkg-info.txt."
                ),
                ["dpkg-query"],
                "Practise querying installed files with dpkg -L and file ownership with dpkg -S.",
                [
                    f"Check: dpkg -L {tool_pkg}  and  dpkg -S /etc/{etc_sub}/tool.conf",
                    f"Write /usr/local/share/{ctx.var('share_subdir')}/tool.txt on line 1 and {tool_pkg} on line 2 of {work}/answers/dpkg-info.txt.",
                ],
            ),
            Task(
                3,
                "Check package version with apt-cache policy",
                (
                    f"Use apt-cache policy {tool_pkg} to find its installed version and write "
                    f"only that version string to {work}/answers/version.txt."
                ),
                ["apt-policy"],
                "Practise checking installed and candidate versions with apt-cache policy.",
                [
                    f"Run: apt-cache policy {tool_pkg}",
                    f"Write the Installed version ({ctx.var('tool_ver')}) to {work}/answers/version.txt.",
                ],
            ),
            Task(
                4,
                "Hold a package against upgrades",
                (
                    f"Place {tool_pkg} on hold using apt-mark so apt will not automatically "
                    f"upgrade or remove it."
                ),
                ["apt-hold"],
                "Practise holding and unholding packages with apt-mark hold / showhold.",
                [
                    "Use apt-mark hold <package> and verify with apt-mark showhold.",
                    f"Run: sudo apt-mark hold {tool_pkg}",
                ],
            ),
            Task(
                5,
                "Purge a retired package and its config files",
                (
                    f"The retired package {purge_pkg} is installed with a configuration file at "
                    f"/etc/{etc_sub}/purge.conf. Purge {purge_pkg} completely so both the "
                    f"package and its configuration file are removed."
                ),
                ["apt-purge"],
                "Practise the difference between apt remove (keeps conffiles) and apt purge (removes conffiles).",
                [
                    "Plain 'apt remove' leaves /etc conffiles behind; use 'apt-get purge' or 'dpkg -P'.",
                    f"Run: sudo apt-get purge -y {purge_pkg}",
                ],
            ),
            Task(
                6,
                "Resolve a broken dependency and half-configured package",
                (
                    f"Install {work}/incoming/{broken_pkg}_1.0-1_all.deb. It depends on a library "
                    f"in the local APT repository and its post-install script requires "
                    f"/etc/{etc_sub}/service.conf to set READY=yes. Resolve the dependency, fix "
                    f"the configuration, and leave {broken_pkg} and its dependency cleanly installed."
                ),
                ["apt-install", "break-fix"],
                "Practise repairing unmet dependencies (apt-get -f install) and half-configured packages (dpkg --configure -a).",
                [
                    f"Try: sudo dpkg -i {work}/incoming/{broken_pkg}_1.0-1_all.deb, read the error, fix /etc/{etc_sub}/service.conf to READY=yes, then fix dependencies.",
                    f"Run: echo READY=yes | sudo tee /etc/{etc_sub}/service.conf && sudo apt-get install -y -f {work}/incoming/{broken_pkg}_1.0-1_all.deb",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        tool_pkg = ctx.var("tool_pkg")
        lib_pkg = ctx.var("lib_pkg")
        purge_pkg = ctx.var("purge_pkg")
        broken_pkg = ctx.var("broken_pkg")
        etc_sub = ctx.var("etc_subdir")
        share_sub = ctx.var("share_subdir")

        if number == 1:
            status = _dpkg_status(tool_pkg)
            if status not in ("install ok installed", "hold ok installed"):
                return Grade(False, f"{tool_pkg} is not installed (dpkg status: '{status or 'not installed'}').")
            return Grade(True, f"{tool_pkg} is installed.")

        if number == 2:
            ans = work / "answers" / "dpkg-info.txt"
            if not ans.is_file():
                return Grade(False, "answers/dpkg-info.txt was not created.")
            lines = [line.strip() for line in (read_text(ans) or "").splitlines() if line.strip()]
            expected_path = f"/usr/local/share/{share_sub}/tool.txt"
            if len(lines) < 2:
                return Grade(False, "answers/dpkg-info.txt must have two lines: path to tool.txt and owning package name.")
            if lines[0] != expected_path:
                return Grade(False, f"Line 1 was '{lines[0]}', expected '{expected_path}'.")
            if lines[1] != tool_pkg:
                return Grade(False, f"Line 2 was '{lines[1]}', expected '{tool_pkg}'.")
            return Grade(True, "dpkg -L and dpkg -S output recorded accurately.")

        if number == 3:
            ans = work / "answers" / "version.txt"
            if not ans.is_file():
                return Grade(False, "answers/version.txt was not created.")
            got = (read_text(ans) or "").strip()
            if got != ctx.var("tool_ver"):
                return Grade(False, f"Expected version '{ctx.var('tool_ver')}', got '{got}'.")
            return Grade(True, "Installed package version recorded.")

        if number == 4:
            holds = set(run(["apt-mark", "showhold"], check=False).stdout.split())
            if tool_pkg not in holds:
                return Grade(False, f"{tool_pkg} is not currently on hold.")
            return Grade(True, f"{tool_pkg} is held.")

        if number == 5:
            status = _dpkg_status(purge_pkg)
            conf = HOST_CONFIG["etc_dir"] / etc_sub / "purge.conf"
            if status:
                return Grade(False, f"{purge_pkg} still has dpkg status '{status}' (use purge, not remove).")
            if conf.exists():
                return Grade(False, f"{conf} still exists; package was not purged.")
            return Grade(True, f"{purge_pkg} and its configuration file were purged.")

        if number == 6:
            b_status = _dpkg_status(broken_pkg)
            l_status = _dpkg_status(lib_pkg)
            if b_status != "install ok installed":
                return Grade(False, f"{broken_pkg} status is '{b_status or 'not installed'}', expected 'install ok installed'.")
            if l_status != "install ok installed":
                return Grade(False, f"Dependency {lib_pkg} status is '{l_status or 'not installed'}', expected 'install ok installed'.")
            conf = (read_text(HOST_CONFIG["etc_dir"] / etc_sub / "service.conf") or "").strip()
            if "READY=yes" not in conf.splitlines():
                return Grade(False, f"/etc/{etc_sub}/service.conf does not contain READY=yes.")
            audit = run(["dpkg", "--audit"], check=False).stdout.strip()
            if broken_pkg in audit or lib_pkg in audit:
                return Grade(False, f"dpkg --audit still reports problems: {audit}")
            return Grade(True, f"{broken_pkg} and {lib_pkg} are cleanly installed and configured.")

        return Grade(False, f"Unknown task {number}.")
