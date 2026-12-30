"""Lab: networking inside isolated network namespaces."""

from __future__ import annotations

import os
import random
import shutil
import time
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import run, read_text


class NetworkingLab(Lab):
    id = "networking"
    title = "Networking in isolated namespaces"
    topic = "networking"
    difficulty = "intermediate"
    summary = "Configure addresses, routes, ports, and name resolution without touching the VM network."
    skills = ["addresses", "routes", "ports", "dns", "break-fix"]
    distro_notes = (
        "Ubuntu uses iproute2 for addresses, routes, and network namespaces. "
        "Older ifconfig workflows still appear on some systems, but ip is the "
        "supported tool on current Ubuntu Server."
    )
    scenario = (
        "Two lab namespaces are wired together, but they have no addresses yet. A "
        "hostname in one namespace points at the wrong place. The VM's SSH "
        "network must stay untouched."
    )
    root_reason = (
        "Network namespaces require root. The lab creates its own namespaces and "
        "does not change the VM's SSH address, routes, or DNS configuration."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        third = rng.randint(20, 200)
        host = rng.randint(1, 200)
        port = rng.randint(18000, 28000)
        return {
            "token": mark,
            "nsa": f"lpl{mark}a",
            "nsb": f"lpl{mark}b",
            "ifa": "vetha",
            "ifb": "vethb",
            "ipa": f"10.{third}.{host}.1",
            "ipb": f"10.{third}.{host}.2",
            "prefix": 24,
            "extra_net": f"192.168.{host}.0/24",
            "extra_ip": f"192.168.{host}.1",
            "port": port,
            "hostname": f"db-{mark}.lab",
        }

    def setup(self, ctx: LabContext) -> None:
        nsa = ctx.var("nsa")
        nsb = ctx.var("nsb")
        for name in (nsa, nsb):
            existing = run(["ip", "netns", "list"], check=False)
            if name in existing.stdout.split():
                raise RuntimeError(
                    f"Network namespace {name} already exists. The lab will not reuse it."
                )

        run(["ip", "netns", "add", nsa])
        ctx.track("netns", name=nsa)
        run(["ip", "netns", "add", nsb])
        ctx.track("netns", name=nsb)

        # Create the veth pair in namespace A, then move one end to namespace B.
        run(["ip", "netns", "exec", nsa, "ip", "link", "add", ctx.var("ifa"), "type", "veth", "peer", "name", ctx.var("ifb")])
        run(["ip", "netns", "exec", nsa, "ip", "link", "set", ctx.var("ifb"), "netns", nsb])

        netns_dir = Path("/etc/netns") / nsa
        if netns_dir.exists():
            raise RuntimeError(f"{netns_dir} already exists. The lab will not reuse it.")
        parent = netns_dir.parent
        if not parent.exists() and not parent.is_symlink():
            parent.mkdir()
            marker = Path("/var/lib/linux-practice-labs/created-etc-netns")
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.touch()
        netns_dir.mkdir(parents=True)
        ctx.track("path", path=str(netns_dir))
        # Break-and-fix: the hostname points at the wrong address.
        (netns_dir / "hosts").write_text(
            self.data_text("hosts", hostname=ctx.var("hostname")),
            encoding="utf-8",
        )

        self._start_listener(ctx)
        answers = ctx.workdir / "answers"
        answers.mkdir()
        shutil.copyfile(self.data_dir / "README.txt", ctx.workdir / "README.txt")
        chown_student(ctx.workdir, ctx.student)

    def restore(self, ctx: LabContext) -> None:
        # Namespaces do not survive reboot. Recreate only the lab namespaces if they vanished.
        existing = run(["ip", "netns", "list"], check=False).stdout.split()
        nsa = str(ctx.variables.get("nsa", ""))
        nsb = str(ctx.variables.get("nsb", ""))
        if nsa and nsa not in existing and nsb and nsb not in existing:
            # A reboot wiped the namespaces. Recreate the empty lab topology.
            # Student configuration is gone, which is expected after a reboot.
            try:
                self.setup_network_only(ctx)
            except Exception:
                return

    def setup_network_only(self, ctx: LabContext) -> None:
        nsa = ctx.var("nsa")
        nsb = ctx.var("nsb")
        run(["ip", "netns", "add", nsa], check=False)
        run(["ip", "netns", "add", nsb], check=False)
        run(
            [
                "ip",
                "netns",
                "exec",
                nsa,
                "ip",
                "link",
                "add",
                ctx.var("ifa"),
                "type",
                "veth",
                "peer",
                "name",
                ctx.var("ifb"),
            ],
            check=False,
        )
        run(["ip", "netns", "exec", nsa, "ip", "link", "set", ctx.var("ifb"), "netns", nsb], check=False)
        self._start_listener(ctx)

    def tasks(self, ctx: LabContext) -> list[Task]:
        nsa = ctx.var("nsa")
        nsb = ctx.var("nsb")
        ifa = ctx.var("ifa")
        ifb = ctx.var("ifb")
        ipa = ctx.var("ipa")
        ipb = ctx.var("ipb")
        prefix = ctx.var("prefix")
        extra_net = ctx.var("extra_net")
        extra_ip = ctx.var("extra_ip")
        hostname = ctx.var("hostname")
        port_file = ctx.workdir / "answers" / "port.txt"
        return [
            Task(
                1,
                "Address the lab links",
                (
                    f"In namespace {nsa}, assign {ipa}/{prefix} to {ifa} and bring the link up. "
                    f"In namespace {nsb}, assign {ipb}/{prefix} to {ifb} and bring the link up. "
                    "Also bring up the loopback interface in both namespaces."
                ),
                ["addresses"],
                "Practice assigning addresses and bringing interfaces up inside a namespace.",
                [
                    "ip netns exec runs a command inside one namespace.",
                    "ip addr add sets an address; ip link set up brings the link up.",
                    "Loopback is named lo.",
                ],
            ),
            Task(
                2,
                "Reach the peer and add a route",
                (
                    f"Make {ipa} able to ping {ipb}. Then add {extra_ip}/32 on loopback in {nsb} "
                    f"and add a route in {nsa} so {extra_net} is reached via {ipb}."
                ),
                ["routes", "addresses"],
                "Practice checking connectivity and adding a static route.",
                [
                    "The two lab addresses are on the same subnet, so ping should work once both links are up.",
                    "The extra address belongs on the peer namespace.",
                    "ip route add can send a remote subnet through the peer.",
                ],
            ),
            Task(
                3,
                "Find the listening port",
                (
                    f"A lab service is listening in namespace {nsb}. Write the TCP port number, "
                    f"and nothing else, to {port_file}."
                ),
                ["ports"],
                "Practice finding a listening TCP port with ss.",
                [
                    "Look inside the namespace that runs the service.",
                    "ss can show listening TCP sockets.",
                    "Save only the port number.",
                ],
            ),
            Task(
                4,
                "Resolve the lab hostname",
                (
                    f"Make {hostname} resolve to {ipb} inside namespace {nsa}. "
                    f"The namespace uses /etc/netns/{nsa}/hosts."
                ),
                ["dns"],
                "Practice fixing name resolution for an isolated namespace.",
                [
                    "This lab uses a hosts file rather than a public DNS server.",
                    f"The hosts file for the namespace is /etc/netns/{nsa}/hosts.",
                    "getent hosts can test the result inside the namespace.",
                ],
            ),
            Task(
                5,
                "Repair the broken name",
                (
                    f"{hostname} currently resolves to the wrong address, so the lab connection "
                    f"by name fails. Repair name resolution so {hostname} resolves to {ipb} "
                    f"and a TCP connection from {nsa} to {hostname} on the service port succeeds."
                ),
                ["break-fix", "dns", "ports"],
                "Practice tracing a failed connection to a wrong hosts entry.",
                [
                    "The service can already listen once the namespaces are addressed.",
                    "Check what address the hostname resolves to.",
                    "After the hosts file is corrected, connect by name.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        nsa = str(ctx.var("nsa"))
        nsb = str(ctx.var("nsb"))
        ifa = str(ctx.var("ifa"))
        ifb = str(ctx.var("ifb"))
        ipa = str(ctx.var("ipa"))
        ipb = str(ctx.var("ipb"))
        extra_net = str(ctx.var("extra_net"))
        extra_ip = str(ctx.var("extra_ip"))
        hostname = str(ctx.var("hostname"))
        port = int(ctx.var("port"))

        if number == 1:
            if not _has_address(nsa, ifa, ipa):
                return Grade(False, f"{ifa} in {nsa} does not have address {ipa}.")
            if not _has_address(nsb, ifb, ipb):
                return Grade(False, f"{ifb} in {nsb} does not have address {ipb}.")
            if not _link_up(nsa, ifa) or not _link_up(nsb, ifb):
                return Grade(False, "One of the lab links is still down.")
            if not _link_up(nsa, "lo") or not _link_up(nsb, "lo"):
                return Grade(False, "Loopback is not up in both lab namespaces.")
            return Grade(True, "The lab links are addressed and up.")

        if number == 2:
            ping = run(["ip", "netns", "exec", nsa, "ping", "-c", "1", "-W", "2", ipb], check=False)
            if ping.returncode != 0:
                return Grade(False, f"{nsa} cannot ping {ipb}.")
            if not _has_address(nsb, "lo", extra_ip):
                return Grade(False, f"Loopback in {nsb} does not have {extra_ip}.")
            route = run(["ip", "netns", "exec", nsa, "ip", "route", "show", extra_net], check=False)
            if ipb not in route.stdout:
                return Grade(False, f"{nsa} does not have a route to {extra_net} via {ipb}.")
            return Grade(True, "Peer connectivity and the extra route are in place.")

        if number == 3:
            report = ctx.workdir / "answers" / "port.txt"
            text = (read_text(report) or "").strip()
            if text != str(port):
                return Grade(False, "answers/port.txt does not contain the listening TCP port.")
            return Grade(True, "The listening port was recorded correctly.")

        if number == 4:
            resolved = _resolve(nsa, hostname)
            if resolved != ipb:
                return Grade(False, f"{hostname} does not resolve to {ipb} inside {nsa}.")
            return Grade(True, "The lab hostname resolves to the peer address.")

        if number == 5:
            resolved = _resolve(nsa, hostname)
            if resolved != ipb:
                return Grade(False, f"{hostname} still resolves to the wrong address.")
            if not _tcp_connect(nsa, hostname, port):
                return Grade(False, f"A TCP connection to {hostname} on the service port failed.")
            return Grade(True, "The hostname is fixed and the service is reachable by name.")

        return Grade(False, "Unknown task.")

    def cleanup(self, ctx: LabContext) -> None:
        for key in ("nsa", "nsb"):
            name = ctx.variables.get(key)
            if name:
                run(["ip", "netns", "del", str(name)], check=False)
        super().cleanup(ctx)

    def _start_listener(self, ctx: LabContext) -> None:
        nsb = str(ctx.var("nsb"))
        port = int(ctx.var("port"))
        # Bind to all addresses inside the namespace. The listener is a lab process, not student content.
        script = (
            "import socket, threading\n"
            "s = socket.socket()\n"
            "s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
            f"s.bind(('0.0.0.0', {port}))\n"
            "s.listen(5)\n"
            "while True:\n"
            "    conn, _ = s.accept()\n"
            "    conn.sendall(b'lab-ok')\n"
            "    conn.close()\n"
        )
        proc = __import__("subprocess").Popen(
            ["ip", "netns", "exec", nsb, "python3", "-c", script],
            stdout=__import__("subprocess").DEVNULL,
            stderr=__import__("subprocess").DEVNULL,
        )
        ctx.track("process", pid=proc.pid)
        time.sleep(0.2)


def _has_address(namespace: str, interface: str, address: str) -> bool:
    completed = run(
        ["ip", "netns", "exec", namespace, "ip", "-4", "addr", "show", "dev", interface],
        check=False,
    )
    return address in completed.stdout


def _link_up(namespace: str, interface: str) -> bool:
    completed = run(
        ["ip", "netns", "exec", namespace, "ip", "link", "show", "dev", interface],
        check=False,
    )
    return "UP" in completed.stdout or "state UP" in completed.stdout or "LOWER_UP" in completed.stdout


def _resolve(namespace: str, hostname: str) -> str | None:
    completed = run(["ip", "netns", "exec", namespace, "getent", "hosts", hostname], check=False)
    if completed.returncode != 0:
        return None
    parts = completed.stdout.split()
    return parts[0] if parts else None


def _tcp_connect(namespace: str, host: str, port: int) -> bool:
    script = (
        "import socket, sys\n"
        "s = socket.socket()\n"
        "s.settimeout(2)\n"
        f"s.connect(({host!r}, {port}))\n"
        "data = s.recv(16)\n"
        "sys.exit(0 if data.startswith(b'lab-ok') else 1)\n"
    )
    completed = run(["ip", "netns", "exec", namespace, "python3", "-c", script], check=False)
    return completed.returncode == 0
