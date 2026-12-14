#!/usr/bin/env bash
# Hosted-only transport smoke. Caller supplies an empty runner temp subdirectory.
set -euo pipefail
repo=eddiefiggie/ddo-loadout-optimizer
source_sha=16a859f4c26957f1d44f5c250784efff7bd4b9c0
tree=688c904d559d4f3a649fb6f759eb54eff995cfc7
api="repos/$repo/actions"
test "$GITHUB_REPOSITORY" = "$repo"
test "$GITHUB_RUN_ATTEMPT" = 1
test "$(git rev-parse HEAD)" = "$EVENT_HEAD"
mkdir "$RUNNER_TEMP/transport"
gh api "$api/runs/$GITHUB_RUN_ID" | jq -e --arg run "$GITHUB_RUN_ID" --arg sha "$EVENT_HEAD" \
  --arg repo "$repo" --arg rid "$GITHUB_REPOSITORY_ID" '
  (.id|tostring)==$run and .run_attempt==1 and .event=="pull_request" and
  .head_sha==$sha and .head_branch=="rehearsal/1275-offline" and
  .repository.full_name==$repo and (.repository.id|tostring)==$rid and
  .head_repository.full_name==$repo and (.head_repository.id|tostring)==$rid and
  .path==".github/workflows/transport-rehearsal.yml"' >/dev/null
cd "$RUNNER_TEMP/transport"
case "$1" in
  sample)
    run=49318912867
    id=16767029044
    name=pages-49318912867-1
    outer=fa609cd0f4a2f819571045eed0731f07cdee52fff4a2b4f44f0aed26404988b9
    branch=main
    sha=$source_sha
    test "$(git -C "$GITHUB_WORKSPACE/site" rev-parse 'HEAD^{tree}')" = "$tree"
    test "$(git -C "$GITHUB_WORKSPACE/site" rev-parse HEAD)" = "$sha"
    gh api "$api/runs/$run/attempts/1" | jq -e --arg sha "$sha" --arg repo "$repo" '
      .id==49318912867 and .run_attempt==1 and .repository.full_name==$repo and
      .path==".github/workflows/deploy.yml" and .event=="push" and .head_branch=="main"
      and .head_sha==$sha and .status=="completed" and .conclusion=="success"' >/dev/null
    gh api "$api/runs/$run/attempts/1/jobs" | jq -e '
      .total_count==8 and all(.jobs[];.conclusion=="success") and
      ([.jobs[].name]|sort)==(["prepare","javascript","Python shard 0","Python shard 1",
      "Python shard 2","Audit Python receipts","verify","deploy"]|sort)' >/dev/null
    ;;
  roundtrip)
    run=$GITHUB_RUN_ID
    id=$NEW_ID
    name="transport-$run-1"
    outer=${NEW_DIGEST#sha256:}
    branch=rehearsal/1275-offline
    sha=$EVENT_HEAD
    ;;
  *) exit 1 ;;
esac
[[ "$id" =~ ^[1-9][0-9]*$ && "$outer" =~ ^[0-9a-f]{64}$ ]]
gh api "$api/artifacts/$id" >meta.json
jq -e --arg id "$id" --arg run "$run" --arg rid "$GITHUB_REPOSITORY_ID" \
  --arg branch "$branch" --arg sha "$sha" --arg name "$name" --arg digest "sha256:$outer" '
  (.id|tostring)==$id and .name==$name and .expired==false and
  (.expires_at|fromdateiso8601)>now and .digest==$digest and
  (.workflow_run.id|tostring)==$run and .workflow_run.head_sha==$sha and
  (.workflow_run.repository_id|tostring)==$rid and
  (.workflow_run.head_repository_id|tostring)==$rid and .workflow_run.head_branch==$branch and
  .size_in_bytes>0 and
  .size_in_bytes<=268435456' meta.json >/dev/null
if [[ "$1" == sample ]]; then
  jq -e '.size_in_bytes==4533959 and .expires_at=="2026-12-15T15:15:11Z"' meta.json >/dev/null
fi
gh api "$api/artifacts/$id/zip" >package.zip
test "$(stat -c %s package.zip)" = "$(jq -r .size_in_bytes meta.json)"
echo "$outer  package.zip" | sha256sum --strict -c -
if [[ "$1" == sample ]]; then
  # Digest derived only after authenticating this exact trusted envelope.
  inner=$(python - <<'PY'
import hashlib, zipfile
with zipfile.ZipFile("package.zip") as archive:
    if archive.namelist() != ["artifact.tar"] or archive.getinfo("artifact.tar").file_size > 256*1024**2:
        raise ValueError("invalid transport package")
    with archive.open("artifact.tar") as stream:
        print(hashlib.file_digest(stream, "sha256").hexdigest())
PY
)
  manifest=$(python "$GITHUB_WORKSPACE/scripts/pages_site_manifest.py" "$GITHUB_WORKSPACE/site/web")
else
  inner=$SOURCE_INNER
  manifest=$SOURCE_MANIFEST
fi
PYTHONPATH="$GITHUB_WORKSPACE" python - "$outer" "$inner" "$manifest" <<'PYTHON'
from pathlib import Path
import sys
from scripts.rehearsal.pages_transfer import verify_package

verify_package(Path("package.zip"), Path("artifact.tar"), *sys.argv[1:])
PYTHON
printf 'inner=%s\nmanifest=%s\n' "$inner" "$manifest" >>"$GITHUB_OUTPUT"
