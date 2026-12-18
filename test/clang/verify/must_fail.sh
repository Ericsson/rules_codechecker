#!/bin/bash
# Verify that an analysis test of a defect source fails
#
# Usage: must_fail.sh TEST_SCRIPT

if "$1"; then
    echo "FAIL: the analysis of a defect source passed"
    exit 1
fi

echo "PASS"
