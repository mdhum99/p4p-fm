#!/usr/bin/env python3
"""Push git refs to GitHub over SSH via paramiko (bypasses broken getpwuid).

Uses side-band-64k (GitHub advertises it), which is what makes the server
actually accept our pack: the update command goes on band 0.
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
    # NOTE: do NOT send the 0000 flush before reading the advertisement —
    # GitHub closes the session silently if stdin sees EOF/flush too early.
    # read advertisement
    adv = b""
    while not adv.endswith(b"0000") and not chan.exit_status_ready():
        if chan.recv_ready():
            adv += chan.recv(65536)
    # pkt parse (refs only, ignore caps line NUL part)
    refs, caps = {}, ""
    for raw in adv.split(b"\n"):
        s = raw.decode(errors="replace")
        if len(s) < 4:
            continue
        body = s[4:]
        if "\x00" in body:
            head, caps = body.split("\x00", 1)
        else:
            head = body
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
        return
    assert "side-band-64k" in caps, caps

    # build pack
    revs = sha + "\n--not\n" + old + "\n"
    pack = subprocess.check_output(
        ["git", "pack-objects", "--stdout", "--revs", "--all-progress-implied", "-q"],
        input=revs.encode(), text=False)
    print("pack bytes:", len(pack))

    # send command on band 0, wrapped in side-band
    cmdline = f"{old} {sha} {remote_ref}\x00report-status"
    payload = pkt(cmdline) + b"0000"
    inner = payload + pack
    # side-band chunks: max 65515 data bytes per pkt
    i = 0
    while i < len(inner):
        chunk = inner[i:i + 65515]
        chan.sendall(("%04x" % (len(chunk) + 5)).encode() + b"\x01" + chunk)
        i += 65515
    chan.shutdown_write()

    # read status demuxing side-band
    out, err = b"", b""
    buf = b""
    while True:
        if chan.recv_ready():
            buf += chan.recv(65536)
            while len(buf) >= 4:
                try:
                    ln = int(buf[:4], 16)
                except ValueError:
                    buf = buf[1:]; continue
                if len(buf) < ln:
                    break
                body, buf = buf[4:ln], buf[ln:]
                band = body[0:1]
                data = body[1:]
                if band == b"\x01":
                    out += data
                elif band == b"\x02":
                    err += data
        elif chan.exit_status_ready():
            if chan.recv_ready():
                continue
            break
    print("stderr band:", err.decode(errors="replace")[:300])
    status = out.decode(errors="replace")
    print("status band:", status[:400])
    cli.close()
    if "ok refs" in status:
        print(f"PUSHED {local_ref} ({sha[:7]}) -> {remote_ref}")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
