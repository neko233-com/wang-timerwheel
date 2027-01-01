#!/usr/bin/env python3
"""Maintainer-only gate for the reviewed Wang 1.1.0 Linux x64 compiler.

No installation, network, update or C toolchain. Python is not a dependency
of the Wang library or its runtime. The sidecar is a maintainer declaration,
not a claim of compiler-native enforcement or other-platform qualification.
Use previously verified official release receipt and extracted wang paths.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import tomllib

VERSION = "1.1.0"
TAG = "v1.1.0"
TARGET = "x86_64-unknown-linux-musl"
RELEASE_ID = 505170883
SOURCE = "76c103d5d01efbaba60bd3506e4306779b919fa8"
RECEIPT_BYTES = 2380
RECEIPT_SHA256 = "5862ec4f9d94a44c624ca5d9bac12f7539be65533e5c6816ddeb6168ba85920b"
ARCHIVE_BYTES = 38791382
ARCHIVE_SHA256 = "9d6465bb8af37459560ba5262f45f182c521a9d719ee0f45b4269beb6cc83888"
COMPILER_BYTES = 110468080
COMPILER_SHA256 = "63412b8b59ceaf38681620231b38f37ca93f5346ed38fa10aa49f06042dce6fc"
STABLE = re.compile(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})")

class Refusal(Exception):
    pass

class Unqualified(Exception):
    pass

def need(condition, code):
    if not condition:
        raise Refusal(code)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def ordinary(path, directory=False):
    need(path.is_absolute() and path.resolve(strict=True) == path, "NonCanonicalPath")
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode), "NotOrdinaryPath")
    return info

def snapshot(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def small(path, limit):
    before = ordinary(path)
    need(0 < before.st_size <= limit, "MetadataSize")
    with path.open("rb") as stream:
        need(snapshot(os.fstat(stream.fileno())) == snapshot(before), "MetadataChanged")
        raw = stream.read(limit + 1)
        need(len(raw) == before.st_size and snapshot(os.fstat(stream.fileno())) == snapshot(before), "MetadataChanged")
    need(snapshot(path.lstat()) == snapshot(before), "MetadataChanged")
    return raw

def declaration(raw):
    need(0 < len(raw) <= 1024, "DeclarationSize")
    try:
        data = tomllib.loads(raw.decode("utf-8", errors="strict"))
    except (ValueError, UnicodeError):
        raise Refusal("InvalidDeclaration") from None
    need(set(data) == {"schema", "wang"} and data["schema"] == "wang-toolchain/1", "DeclarationSchema")
    wang = data["wang"]
    need(type(wang) is dict and set(wang) == {"version", "tag"}, "DeclarationKeys")
    version, tag = wang["version"], wang["tag"]
    need(type(version) is str and STABLE.fullmatch(version) is not None and type(tag) is str and tag == "v" + version, "DeclarationVersionTag")
    need(version == VERSION and tag == TAG, "DeclarationNotQualified")
    # TOML's LF/CRLF logical semantics are supported; the public source
    # sidecar itself is canonical LF and checked by the release witness.
    return version

def manifest(raw):
    try:
        data = tomllib.loads(raw.decode("utf-8", errors="strict"))
    except (ValueError, UnicodeError):
        raise Refusal("InvalidManifest") from None
    package = data.get("package")
    need(type(package) is dict and package.get("name") == "wang-timerwheel" and package.get("entry") == "src/Lib.wang", "PackageIdentity")
    version = package.get("version")
    need(type(version) is str and STABLE.fullmatch(version) is not None, "PackageVersion")
    return version

def receipt(raw):
    need(len(raw) == RECEIPT_BYTES and sha(raw) == RECEIPT_SHA256, "ReceiptIdentity")
    data = json.loads(raw)
    need(data["version"] == VERSION and data["cwang"] == "0" and data["target"] == TARGET and data["source_commit"] == SOURCE, "ReceiptTarget")
    need(data["archive"]["bytes"] == ARCHIVE_BYTES and data["archive"]["sha256"] == ARCHIVE_SHA256, "ReceiptArchive")
    need(data["payload"]["wang"]["bytes"] == COMPILER_BYTES and data["payload"]["wang"]["sha256"] == COMPILER_SHA256, "ReceiptCompiler")

def compiler_identity(path):
    before = ordinary(path)
    need(before.st_size == COMPILER_BYTES and os.access(path, os.X_OK), "CompilerSizeMode")
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        need(snapshot(os.fstat(stream.fileno())) == snapshot(before), "CompilerChanged")
        while True:
            part = stream.read(1024 * 1024)
            if not part:
                break
            total += len(part)
            need(total <= COMPILER_BYTES, "CompilerSize")
            digest.update(part)
        need(snapshot(os.fstat(stream.fileno())) == snapshot(before), "CompilerChanged")
    need(total == COMPILER_BYTES and digest.hexdigest() == COMPILER_SHA256, "CompilerHash")
    need(snapshot(path.lstat()) == snapshot(before), "CompilerChanged")
    return snapshot(before)

def qualify(args):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise Unqualified("TargetNotQualified")
    need(os.environ.get("CWANG") == "0", "ExplicitStockModeRequired")
    ordinary(args.root, directory=True)
    declaration(small(args.root / "wang-toolchain.toml", 1024))
    package_version = manifest(small(args.root / "wang.toml", 1048576))
    receipt(small(args.receipt, 1024 * 1024))
    identity = compiler_identity(args.compiler)
    # Only the exact receipt-pinned compiler is executed, for version output.
    # This is an ordinary trusted maintainer checkout, not a hostile concurrent
    # path-replacement sandbox. No search PATH, update or build is performed.
    child = subprocess.run([str(args.compiler), "--version"], cwd=args.root,
        env={"PATH": "", "CWANG": "0", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
        stdin=subprocess.DEVNULL, capture_output=True, timeout=15, check=False)
    need(child.returncode == 0 and child.stdout == b"wang 1.1.0\n" and child.stderr == b"", "CompilerVersion")
    need(snapshot(args.compiler.lstat()) == identity, "CompilerChanged")
    return {"format": "wang-maintainer-toolchain/1", "status": "Qualified",
            "scope": "Maintainer declaration and exact compiler only; not native compiler enforcement, package tests or all platforms.",
            "wang_version": VERSION, "tag": TAG, "package_version": package_version,
            "target": TARGET, "cwang": "0", "release_id": RELEASE_ID,
            "source_commit": SOURCE, "receipt_sha256": RECEIPT_SHA256,
            "compiler_sha256": COMPILER_SHA256}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = qualify(args)
        status = 0
    except Unqualified as error:
        result = {"format": "wang-maintainer-toolchain/1", "status": "Unqualified", "code": str(error)}
        status = 2
    except Refusal as error:
        result = {"format": "wang-maintainer-toolchain/1", "status": "Refused", "code": str(error)}
        status = 1
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        result = {"format": "wang-maintainer-toolchain/1", "status": "Refused", "code": "MetadataOrCompilerUnavailable"}
        status = 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return status

if __name__ == "__main__":
    sys.exit(main())
