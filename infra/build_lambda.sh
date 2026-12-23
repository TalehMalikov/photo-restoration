#!/bin/sh
# build_lambda.sh
#
# Packages the restore Lambda. It needs no pip packages: boto3 is part of
# the Lambda runtime.
#
# Author: Taleh Malikov
##
set -eu
cd "$(dirname "$0")/.."
mkdir -p infra/build
python - <<'PY'
import pathlib, zipfile
with zipfile.ZipFile("infra/build/restore_lambda.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for root in ("common", "shared_kernel", "services/data_lifecycle"):
        for path in sorted(pathlib.Path(root).rglob("*.py")):
            if "tests" not in path.parts:
                # Fixed timestamp, so an unchanged Lambda isn't redeployed.
                info = zipfile.ZipInfo(path.as_posix())
                info.external_attr = 0o644 << 16  # Lambda runs as another user, which must be able to read it
                z.writestr(info, path.read_bytes())
PY
echo "built infra/build/restore_lambda.zip"
