"""Which tests judge the interface, and which only this implementation.

A conformance test uses nothing another implementation of the ABI lacks:
ABI names (abi/entries.json), documented addresses, and bytes the image
itself publishes (a vector, a protocol offset).  The harness enforces the
names: Machine resolves ABI entries only.

A test of OpenII's own build or of a choice the reference does not share
is marked:

    @openii_only("why another image need not pass this")

on a test method or a TestCase class.  Inside it Machine.internal() gives
the build's labels.  tools/conformance.py sets OPENII_CONFORMANCE=1, under
which these tests are skipped and the build's symbol file is never read.
"""

from __future__ import annotations

import functools
import unittest

from .machine import conformance_mode, internals_allowed

MARK = "__openii_only__"


def openii_only(reason: str):
    if not isinstance(reason, str) or not reason.strip():
        raise TypeError("@openii_only needs the reason another image need not pass the test")

    def mark(obj):
        if isinstance(obj, type):
            if not issubclass(obj, unittest.TestCase):
                raise TypeError("@openii_only marks a test method or a TestCase class")
            run = obj.run

            @functools.wraps(run)
            def run_marked(self, result=None):
                with internals_allowed():
                    return run(self, result)
            obj.run = run_marked
            setattr(obj, MARK, reason)
            return unittest.skip(f"OpenII only: {reason}")(obj) if conformance_mode() else obj

        @functools.wraps(obj)
        def test(*args, **kw):
            if conformance_mode():
                raise unittest.SkipTest(f"OpenII only: {reason}")
            with internals_allowed():
                return obj(*args, **kw)
        setattr(test, MARK, reason)
        # skipped before its setUp, which on another image may not even pass
        return unittest.skip(f"OpenII only: {reason}")(test) if conformance_mode() else test
    return mark
