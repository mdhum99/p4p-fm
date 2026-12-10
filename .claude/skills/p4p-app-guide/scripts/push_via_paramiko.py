#!/usr/bin/env python3
"""Push git refs to GitHub over SSH via paramiko (bypasses broken getpwuid).

Why this exists: when macOS Directory Services is down, /usr/bin/ssh dies at
startup with "No user exists for uid 501" (it calls getpwuid before
connecting) — git push becomes impossible. paramiko does not call getpwuid,
so the push works through it.

Protocol notes (learned the hard way, do not "simplify"):
- Do NOT send the 0000 flush before reading the advertisement: GitHub's
  receive-pack closes the session silently if stdin sees EOF/flush too early.
- Do NOT wrap client->server data in side-band frames: side-band-64k only
  demuxes server->client. The command pkt, flush and pack go out RAW.
- Do NOT call chan.shutdown_write(): the server replies only while the
  channel's stdin is still open.

Usage: python3 push_via_paramiko.py refs/heads/main:refs/heads/main
Requires: paramiko (pip3 install --user paramiko) and the repo's ~/.ssh/id_ed25519.
"""
import subprocess, sys, os
import paramiko

HOST, USER, KEY = "github.com", "git", os.path.expanduser("~/.ssh/id_ed25519")
REPO = "mdhum99/p4p-fm"


def pkt(data: str) -> bytes:
    b = data.encode()
    return ("%04x" % (len(b) + 4)).encode() + b


def main() -> None:
    local_ref, remote_ref = sys.argv[1].split(":")
    sha = subprocess.check_output(["git", "rev-parse", local_ref], text=True).strip()

    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cli.connect(HOST, username=USER, key_filename=KEY,
                allow_agent=False, look_for_keys=False, timeout=30)
    chan = cli.get_transport().open_session()
    chan.settimeout(600)
    chan.exec_command(f"git-receive-pack '{REPO}'")

    # read advertisement (no flush first — see docstring)
    adv = b""
    while not adv.endswith(b"0000") and not chan.exit_status_ready():
        if chan.recv_ready():
            adv += chan.recv(65536)
    refs = {}
    for raw in adv.split(b"\n"):
        s = raw.decode(errors="replace")
        if len(s) < 4:
            continue
        head = s[4:].split("\x00")[0]
        try:
            o, name = head.split(" ", 1)
        except ValueError:
            continue
        if name.endswith("^{}"):
            continue
        refs[name] = o
    print("advertised:", refs)
    old = refs.get(remote_ref, "0" * 40)
    if old == sha:
        print("already up to date")
        cli.close()
        return

    # build pack: everything in sha not reachable from remote old
    revs = sha + "\n--not\n" + old + "\n"
    pack = subprocess.check_output(
        ["git", "pack-objects", "--stdout", "--revs", "-q"],
        input=revs.encode(), text=False)
    print("pack bytes:", len(pack))

    # send command pkt + flush + pack RAW in one write, keep stdin open
    cmdline = f"{old} {sha} {remote_ref}\x00report-status"
    chan.sendall(pkt(cmdline) + b"0000" + pack)

    out = b""
    t0 = __import__("time").time()
    while __import__("time").time() - t0 < 60:
        if chan.recv_ready():
            out += chan.recv(65536)
        elif chan.exit_status_ready() and not chan.recv_ready():
            break
        __import__("time").sleep(0.05)
    status = out.decode(errors="replace")
    print("reply:", status[:400])
    cli.close()
    if "ok " + remote_ref in status:
        print(f"PUSHED {local_ref} ({sha[:7]}) -> {remote_ref}")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
