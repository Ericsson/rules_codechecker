# Copyright 2026 Ericsson AB
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for common.check_metadata_failures()."""

import json
import os
import plistlib
import tempfile
import unittest

from src.common import check_metadata_failures


def _write_metadata(directory, analyzers):
    """Write a minimal CodeChecker metadata.json in directory."""
    metadata = {
        "version": 2,
        "tools": [
            {
                "name": "codechecker",
                "analyzers": analyzers,
            }
        ],
    }
    path = os.path.join(directory, "metadata.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(metadata, handle)
    return path


def _write_plist(directory, filename, files, check_names):
    """Write a minimal CodeChecker plist report in directory."""
    diagnostics = [
        {
            "check_name": name,
            "description": f"diagnostic for {name}",
            "location": {"file": 0, "line": 1, "col": 1},
        }
        for name in check_names
    ]
    data = {
        "files": files,
        "diagnostics": diagnostics,
    }
    path = os.path.join(directory, filename)
    with open(path, "wb") as handle:
        plistlib.dump(data, handle)
    return path


class CheckMetadataFailuresTest(unittest.TestCase):
    """Tests for check_metadata_failures()."""

    def test_missing_metadata_passes(self):
        """Missing metadata.json should not fail."""
        with tempfile.TemporaryDirectory() as tmpdir:
            check_metadata_failures(
                os.path.join(tmpdir, "metadata.json"), None
            )

    def test_empty_metadata_passes(self):
        """Empty metadata.json (skipped file) should not fail."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "metadata.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{}")
            check_metadata_failures(path, None)

    def test_no_failures_passes(self):
        """Zero failed analyses should pass."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clangsa": {
                        "analyzer_statistics": {
                            "failed": 0,
                            "failed_sources": [],
                        }
                    }
                },
            )
            check_metadata_failures(path, None)

    def test_failed_without_report_fails(self):
        """Analyzer failure with no plist report must fail."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clangsa": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": ["/src/broken.cc"],
                        }
                    }
                },
            )
            with self.assertRaises(SystemExit) as ctx:
                check_metadata_failures(path, None)
            self.assertEqual(ctx.exception.code, 1)

    def test_failed_with_empty_diagnostics_plist_fails(self):
        """A plist with empty diagnostics does not count as a report."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clang-tidy": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": ["/src/broken.cc"],
                        }
                    }
                },
            )
            _write_plist(
                tmpdir,
                "broken.cc_clang-tidy_abc123.plist",
                [],
                [],
            )
            with self.assertRaises(SystemExit) as ctx:
                check_metadata_failures(path, None)
            self.assertEqual(ctx.exception.code, 1)

    def test_failed_with_only_non_critical_diagnostic_fails(self):
        """Non-CRITICAL warnings must not mask an analyzer failure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clang-tidy": {
                        "analyzer_statistics": {
                            "failed": 0,
                            "failed_sources": [],
                        }
                    },
                    "clangsa": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": ["/src/foo.cc"],
                        }
                    },
                },
            )
            _write_plist(
                tmpdir,
                "foo.cc_clang-tidy_abc123.plist",
                ["/src/foo.cc"],
                ["clang-diagnostic-unused-variable"],
            )
            with self.assertRaises(SystemExit) as ctx:
                check_metadata_failures(path, None)
            self.assertEqual(ctx.exception.code, 1)

    def test_failed_with_critical_error_report_passes(self):
        """
        When clang-diagnostic-error is reported in a plist (like critical.cc),
        analyze must not abort so check_results() can report the CRITICAL.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            src = "/execroot/test/unit/severities/producers/critical.cc"
            path = _write_metadata(
                tmpdir,
                {
                    "clang-tidy": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": [src],
                        }
                    },
                    "clangsa": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": [src],
                        }
                    },
                },
            )
            _write_plist(
                tmpdir,
                "critical.cc_clang-tidy_0123456789abcdef.plist",
                [src],
                ["clang-diagnostic-error"],
            )
            check_metadata_failures(path, None)

    def test_failed_with_header_error_report_passes(self):
        """
        Compile errors in an included header list the header in plist files,
        while the plist filename still identifies the failed TU basename.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clang-tidy": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": ["/src/main.cc"],
                        }
                    },
                    "clangsa": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": ["/src/main.cc"],
                        }
                    },
                },
            )
            _write_plist(
                tmpdir,
                "main.cc_clang-tidy_deadbeef.plist",
                ["/src/broken.h"],
                ["clang-diagnostic-error"],
            )
            check_metadata_failures(path, None)

    def test_mixed_reported_and_unreported_failures_fails(self):
        """An unreported failure must still fail alongside a reported one."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clang-tidy": {
                        "analyzer_statistics": {
                            "failed": 2,
                            "failed_sources": [
                                "/src/critical.cc",
                                "/src/crashed.cc",
                            ],
                        }
                    }
                },
            )
            _write_plist(
                tmpdir,
                "critical.cc_clang-tidy_abc123.plist",
                ["/src/critical.cc"],
                ["clang-diagnostic-error"],
            )
            with self.assertRaises(SystemExit) as ctx:
                check_metadata_failures(path, None)
            self.assertEqual(ctx.exception.code, 1)

    def test_failed_count_without_sources_fails(self):
        """Non-zero failed count with empty failed_sources must fail."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = _write_metadata(
                tmpdir,
                {
                    "clangsa": {
                        "analyzer_statistics": {
                            "failed": 1,
                            "failed_sources": [],
                        }
                    }
                },
            )
            with self.assertRaises(SystemExit) as ctx:
                check_metadata_failures(path, None)
            self.assertEqual(ctx.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
