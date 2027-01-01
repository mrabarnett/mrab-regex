#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from setuptools import setup, Extension
from setuptools.command.build_ext import build_ext
from os.path import abspath, dirname, join
import os
import shutil
import subprocess
import sys
import sysconfig

macros = []
free_threaded = sysconfig.get_config_var("Py_GIL_DISABLED")

if free_threaded:
    macros.append(("Py_GIL_DISABLED", "1"))

class build_ext_pgo(build_ext):
    """Build with profile-guided optimisation if REGEX_PGO=1 is in the environment.

    The extension is built twice. The first build records how it runs
    tools/pgo_training.py, and the second one is optimised for that. This needs
    GCC, or Clang on macOS. With MSVC, it's built as usual.
    """
    def build_extension(self, ext):
        if os.environ.get("REGEX_PGO") != "1" or self.compiler.compiler_type != "unix":
            return super().build_extension(ext)

        self.force = True
        profile = abspath(join(self.build_temp, "profile"))
        clang = sys.platform == "darwin"

        # A build for another version of Python may have left its profile here.
        shutil.rmtree(profile, ignore_errors=True)
        ext.extra_compile_args = ext.extra_link_args = ["-fprofile-generate=" + profile]
        super().build_extension(ext)

        # The folder that has the regex package with the extension in it.
        folder = dirname(dirname(abspath(self.get_ext_fullpath(ext.name))))
        # -B, or the __pycache__ folders would end up in the wheel.
        command = [sys.executable, "-B", join("tools", "pgo_training.py")]
        machine = self.plat_name.rpartition("-")[2]
        if clang and machine != "universal2":
            # Python itself is usually universal, and runs as the host's machine.
            command[ : 0] = ["arch", "-" + machine]
        subprocess.check_call(command, env=dict(os.environ, PYTHONPATH=folder,
          PYTHONDONTWRITEBYTECODE="1"))

        if clang:
            subprocess.check_call(["xcrun", "llvm-profdata", "merge", "-o",
              profile + ".profdata", profile])
            use = ["-fprofile-use=" + profile + ".profdata"]
        else:
            # What the training doesn't run is optimised as usual, not for size.
            use = ["-fprofile-use=" + profile, "-fprofile-partial-training",
              "-fprofile-correction"]

        ext.extra_compile_args = use
        ext.extra_link_args = []
        super().build_extension(ext)

setup(
    cmdclass={'build_ext': build_ext_pgo},
    ext_modules=[Extension('regex._regex', ['src/_regex.c',
      'src/_regex_unicode.c'], define_macros=macros)],
)
