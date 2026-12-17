# COPYRIGHT (c) 2026 by Featuremine Corporation.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Run with python -m unittest discover -s tests -v; requires CMake and C/C++."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = (ROOT / "fmconfig-config.cmake").as_posix()


def run(*args):
    result = subprocess.run(args, text=True, capture_output=True)
    if result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout


class FmConfigTest(unittest.TestCase):
    def test_platform_and_standard_contracts(self):
        platforms = [("Windows", "MSVC"), ("Windows", "ClangCL"),
                     ("Windows", "GNU"), ("Windows", "Clang"),
                     ("Linux", "GNU"), ("Linux", "Clang"), ("Darwin", "AppleClang")]
        for system, compiler in platforms:
            for custom in (False, True):
                with self.subTest(system=system, compiler=compiler, custom=custom):
                    with tempfile.TemporaryDirectory(prefix="fm config ") as directory:
                        source = Path(directory)
                        windows = system == "Windows"
                        msvc = compiler in ("MSVC", "ClangCL")
                        script = f"""
cmake_minimum_required(VERSION 3.20)
project(ConfigContract NONE)
set(WIN32 {int(windows)})
set(UNIX {int(not windows)})
set(APPLE {int(system == 'Darwin')})
set(MSVC {int(msvc)})
set(CMAKE_SYSTEM_NAME {system})
set(CMAKE_CXX_COMPILER_ID {'Clang' if compiler == 'ClangCL' else compiler})
set(CMAKE_C_COMPILER_VERSION 13.2)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
set(CMAKE_C_FLAGS_DEBUG "toolchain C debug")
set(CMAKE_CXX_FLAGS_DEBUG "toolchain CXX debug")
set(CMAKE_C_FLAGS_RELEASE "toolchain C release")
set(CMAKE_CXX_FLAGS_RELEASE "toolchain CXX release")
"""
                        if custom:
                            script += "set(CMAKE_C_STANDARD 17)\nset(CMAKE_CXX_STANDARD 23)\n"
                        script += f'include("{CONFIG}")\nfm_config()\n'
                        script += """
function(expect_equal variable expected)
    if(NOT "${${variable}}" STREQUAL "${expected}")
        message(FATAL_ERROR "${variable}: expected '${expected}', got '${${variable}}'")
    endif()
endfunction()
expect_equal(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
"""
                        script += f'expect_equal(CMAKE_CXX_STANDARD {23 if custom else 20})\n'
                        if custom:
                            script += 'expect_equal(CMAKE_C_STANDARD 17)\n'
                            script += 'expect_equal(C_STD_FLAG "")\n'
                        elif compiler == "GNU":
                            script += 'expect_equal(C_STD_FLAG "-std=gnu2x")\n'
                        else:
                            script += 'expect_equal(CMAKE_C_STANDARD 23)\n'
                        if windows:
                            script += """
expect_equal(CMAKE_C_FLAGS_DEBUG "toolchain C debug")
expect_equal(CMAKE_CXX_FLAGS_DEBUG "toolchain CXX debug")
expect_equal(CMAKE_C_FLAGS_RELEASE "toolchain C release")
expect_equal(CMAKE_CXX_FLAGS_RELEASE "toolchain CXX release")
expect_equal(CMAKE_EXE_LINKER_FLAGS "")
expect_equal(CMAKE_SHARED_LINKER_FLAGS "")
expect_equal(CMAKE_POSITION_INDEPENDENT_CODE "")
expect_equal(CMAKE_C_VISIBILITY_PRESET "")
if(MSVC AND (NOT CMAKE_C_FLAGS MATCHES "/Zc:preprocessor" OR NOT CMAKE_CXX_FLAGS MATCHES "/W4"))
    message(FATAL_ERROR "MSVC preprocessor/warning flags are missing")
endif()
"""
                        else:
                            script += 'expect_equal(CMAKE_C_FLAGS_RELEASE "-O3 -DNDEBUG")\n'
                            script += 'expect_equal(CMAKE_CXX_FLAGS_DEBUG "-g -O0")\n'
                            script += 'expect_equal(CMAKE_POSITION_INDEPENDENT_CODE ON)\n'
                            if system == "Darwin":
                                script += 'expect_equal(CMAKE_SHARED_LINKER_FLAGS "")\n'
                            else:
                                script += """
if(NOT CMAKE_SHARED_LINKER_FLAGS MATCHES "--exclude-libs,ALL")
    message(FATAL_ERROR "Missing Unix linker settings")
endif()
"""
                            if compiler == "GNU":
                                script += """
if(NOT CMAKE_EXE_LINKER_FLAGS MATCHES "-static-libgcc -static-libstdc[+][+]")
    message(FATAL_ERROR "Missing existing GNU runtime settings")
endif()
"""
                        (source / "CMakeLists.txt").write_text(script)
                        run("cmake", "-S", str(source), "-B", str(source / "build"))

    def test_native_build_and_runtime(self):
        for static in ((False, True) if os.name == "nt" else (False,)):
            with self.subTest(static_runtime=static):
                with tempfile.TemporaryDirectory(prefix="fm native ") as directory:
                    source = Path(directory)
                    (source / "CMakeLists.txt").write_text(f"""
cmake_minimum_required(VERSION 3.20)
project(NativeSmoke C CXX)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
include("{CONFIG}")
fm_config()
if(NOT CMAKE_C_STANDARD EQUAL 11 OR NOT CMAKE_CXX_STANDARD EQUAL 17)
    message(FATAL_ERROR "Requested language standards were overwritten")
endif()
enable_testing()
add_executable(smoke_c smoke.c)
add_executable(smoke_cxx smoke.cpp)
foreach(target smoke_c smoke_cxx)
    target_compile_definitions(${{target}} PRIVATE EXPECT_STATIC={int(static)})
    add_test(NAME ${{target}} COMMAND ${{target}})
endforeach()
""")
                    code = """
#if defined(_MSC_VER)
#if EXPECT_STATIC && defined(_DLL)
#error Expected the requested static MSVC runtime
#elif !EXPECT_STATIC && !defined(_DLL)
#error Expected the default dynamic MSVC runtime
#endif
#endif
int main(void) { return 0; }
"""
                    (source / "smoke.c").write_text(code)
                    (source / "smoke.cpp").write_text(code)
                    build = source / "build"
                    args = ["cmake", "-S", str(source), "-B", str(build)]
                    if static:
                        args += ["-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded$<$<CONFIG:Debug>:Debug>"]
                    run(*args)
                    for configuration in ("Debug", "Release"):
                        if os.name != "nt":
                            run(*args, "-DCMAKE_BUILD_TYPE=" + configuration)
                        run("cmake", "--build", str(build), "--config", configuration, "--parallel", "2")
                        run("ctest", "--test-dir", str(build), "-C", configuration, "--output-on-failure")


if __name__ == "__main__":
    unittest.main()
