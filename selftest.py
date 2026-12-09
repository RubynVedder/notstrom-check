#!/usr/bin/env python3
"""Selbsttest: python selftest.py"""
import sys
import unittest

r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover("tests"))
print(f"Selbsttest: {r.testsRun - len(r.failures) - len(r.errors)}/{r.testsRun} bestanden")
sys.exit(0 if r.wasSuccessful() else 1)
