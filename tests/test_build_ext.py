from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_ext  # noqa: E402
from build_ext import _cmake_configure_args, _sdk_version  # noqa: E402
from sdk_platform import SdkPlatform  # noqa: E402

SDK = Path("/sdk")
BUILD = Path("/build")


def _spec(system: str, tag: str, lib: str, wheel: str, suffix: str) -> SdkPlatform:
    return SdkPlatform(system, tag, lib, wheel, suffix)


def _windows_spec() -> SdkPlatform:
    return _spec("windows", "windows-x86_64", "libyun_sdk.a", "win_amd64", ".pyd")


def test_macos_args_include_deployment_target():
    args = _cmake_configure_args(
        SDK,
        BUILD,
        _spec("darwin", "macos-arm64", "libyun_sdk.a", "macosx_14_0_arm64", ".so"),
        "/py",
        "/pybind11",
    )

    assert "-DCMAKE_OSX_ARCHITECTURES=arm64" in args
    assert "-DCMAKE_OSX_DEPLOYMENT_TARGET=14.0" in args


def test_linux_args_static_link_libstdcxx():
    args = _cmake_configure_args(
        SDK,
        BUILD,
        _spec("linux", "linux-x86_64", "libyun_sdk.a", "manylinux_2_28_x86_64", ".so"),
        "/py",
        "/pybind11",
    )

    assert "-DCMAKE_MODULE_LINKER_FLAGS=-static-libstdc++ -static-libgcc" in args


def test_windows_args_use_mingw_and_static_runtime():
    args = _cmake_configure_args(
        SDK,
        BUILD,
        _windows_spec(),
        "py.exe",
        "/pybind11",
    )

    flags = (
        "-static-libstdc++ -static-libgcc "
        "-Wl,-Bstatic,--whole-archive -lwinpthread -Wl,--no-whole-archive -Wl,-Bdynamic"
    )
    assert "-G" in args and "Ninja" in args
    assert "-DCMAKE_C_COMPILER=gcc" in args
    assert "-DCMAKE_CXX_COMPILER=g++" in args
    assert f"-DCMAKE_MODULE_LINKER_FLAGS={flags}" in args
    assert f"-DCMAKE_SHARED_LINKER_FLAGS={flags}" in args
    assert not any(arg.startswith("-DCMAKE_MSVC_RUNTIME_LIBRARY") for arg in args)


def test_windows_toolchain_rejects_gcc_older_than_13_2(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(build_ext.shutil, "which", lambda name: name)
    monkeypatch.setattr(build_ext.subprocess, "check_output", lambda cmd, text: "13.1.0\n")

    with pytest.raises(SystemExit, match="GCC 13.2"):
        build_ext._check_toolchain(_windows_spec())


def test_windows_toolchain_accepts_gcc_13_2(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(build_ext.shutil, "which", lambda name: name)
    monkeypatch.setattr(build_ext.subprocess, "check_output", lambda cmd, text: "13.2.0\n")

    build_ext._check_toolchain(_windows_spec())


def test_sdk_version_accepts_matching_pin(tmp_path: Path):
    (tmp_path / "VERSION").write_text("0.3.1\n", encoding="utf-8")

    assert _sdk_version(tmp_path, "0.3.1") == "0.3.1"


def test_sdk_version_rejects_mismatched_pin(tmp_path: Path):
    (tmp_path / "VERSION").write_text("0.3.0\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="0.3.1"):
        _sdk_version(tmp_path, "0.3.1")
