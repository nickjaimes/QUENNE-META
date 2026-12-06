"""Ensure the protobuf sources compile under grpcio-tools."""
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

RPC = Path(__file__).resolve().parent.parent / "rpc"

PROTOS = [
    "quenne_common.proto",
    "quenne_meta.proto",
    "quenne_subsystem.proto",
]


@pytest.fixture(scope="session")
def grpcio_tools():
    try:
        import grpc_tools  # noqa: F401
    except ImportError:
        pytest.skip("grpcio-tools not installed (pip install grpcio-tools)")
    return True


@pytest.mark.parametrize("proto", PROTOS)
def test_proto_compiles(grpcio_tools, proto):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [
            sys.executable,
            "-m",
            "grpc_tools.protoc",
            f"-I{RPC}",
            f"--python_out={tmp}",
            f"--grpc_python_out={tmp}",
            str(RPC / proto),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 0, (
            f"protoc failed for {proto}:\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
