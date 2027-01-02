"""Inert #1275 transport measurement. There is deliberately no authorize path."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import zipfile

sys.path.insert(0, str(Path.cwd() / 'scripts'))
import pages_ci_reuse as proof
from pages_site_manifest import site_manifest

REPO = 'eddiefiggie/ddo-loadout-optimizer'
RID = 1311771997
BASE = '950321c96b4f511d2b9eb71173f1677f6a805992'
HEAD = '8a7f7d2ffe8056d33c501302eb27e19390e8dc60'
PREVIEW = '26f5200f50e04e3c83e9b9d537d0a51911d0680f'
RELEASE = '00b079190e471568829b6b22c7f1313982877fe3'
TREE = 'a40158c94661d7af1f2538412dcc12a6c6c6ed41'
DATA = '3b6d3b630e384c99585d87e27ed25d460b69b86b8e0460547c837d3a65ba5c6d'
SITE = '359a55c18b161c2ffbf1cbf7456ba451ec7798307b111207d7fc4cbcb51da98d'
LIMIT = 64 * 1024 * 1024
check = proof.check


def digest(data):
    return hashlib.sha256(data).hexdigest()


def api(path):
    return proof.api(REPO, path)


def release_evidence():
    preview = api('git/commits/' + PREVIEW)
    proof.verify_tested_tree(preview, PREVIEW, TREE, BASE, HEAD)
    release = api('git/commits/' + RELEASE)
    check(release['sha'] == RELEASE and release['tree']['sha'] == TREE
          and [p['sha'] for p in release['parents']] == [BASE]
          and all(c['verification']['verified'] is True for c in (release, preview)), 'signed lineage')
    pr = proof.approved_pr(api(f'commits/{RELEASE}/pulls'), RELEASE, BASE, RID)
    run = api('actions/runs/53327054545')
    check(pr['number'] == 1489 and pr['head']['sha'] == run['head_sha'] == HEAD
          and run['workflow_id'] == 330899015 and run['path'] == proof.CI_PATH
          and run['repository']['id'] == run['head_repository']['id'] == RID
          and run['event'] == 'pull_request' and run['run_attempt'] == 1
          and run['status'] == 'completed' and run['conclusion'] == 'success', 'full run')
    jobs = api('actions/runs/53327054545/attempts/1/jobs')['jobs']
    proof.verified_jobs(run, jobs)
    check(all(j['run_attempt'] == 1 and j['head_sha'] == HEAD for j in jobs), 'mixed attempts')
    # Historical app-authored final summary, never a permission to release this draft.
    note = api('issues/comments/8311730235')
    state = re.search(r'<!-- codex-review-state:v1 (.+?) -->', note['body'])
    check(note['issue_url'].endswith('/issues/1489') and note['user']['id'] == 199175422
          and note['performed_via_github_app']['id'] == 1144995
          and run['updated_at'] < note['updated_at'] < pr['merged_at']
          and 'Draft marked ready' in note['body'] and state
          and json.loads(state[1])['code_review'] == dict(commit_sha=HEAD, status='completed',
              has_any_findings=False, has_unresolved_findings=False), 'review evidence')
    print('Historical only', PREVIEW, HEAD, RELEASE, TREE, run['id'], note['id'], note['updated_at'],
          {j['name']: j['id'] for j in jobs})


def current_site():
    check(proof.command('git', 'rev-parse', 'HEAD', 'HEAD^{tree}').decode().split()
          == [RELEASE, TREE], 'checkout')
    check(sys.version_info[:2] == (3, 12) and proof.command('node', '-v').startswith(b'v20.'), 'tools')
    check(digest(Path('web/data/items.json').read_bytes()) == DATA and site_manifest('web') == SITE,
          'independent site')
    return {p.relative_to('web').as_posix(): digest(p.read_bytes())
            for p in Path('web').rglob('*') if p.is_file()}


def inspect_tar(data, files):
    check(len(data) <= LIMIT, 'tar size')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as tar:
        for name in sorted(files):
            member = tar.next()
            check(member and member.type == tarfile.REGTYPE and member.name == name
                  and not member.linkname and not member.pax_headers and not member.sparse
                  and 0 <= member.size <= LIMIT and digest(tar.extractfile(member).read()) == files[name],
                  'tar member mismatch')
        check(tar.next() is None and not any(data[tar.offset:]), 'extra tar content')


def archive(run, aid, sha, files):
    item = api(f'actions/artifacts/{aid}')
    owner = item['workflow_run']
    check(item['id'] == aid and item['expired'] is False and item['name'] == f'site-{run}-1'
          and owner['repository_id'] == owner['head_repository_id'] == RID
          and owner['head_sha'] == event['pull_request']['head']['sha'] and owner['id'] == run
          and item['digest'] == 'sha256:' + sha and 0 < item['size_in_bytes'] <= LIMIT, 'envelope')
    raw = subprocess.check_output(['gh', 'api', f'repos/{REPO}/actions/artifacts/{aid}/zip'],
                                  stderr=subprocess.PIPE, timeout=120)
    check(len(raw) == item['size_in_bytes'] and digest(raw) == sha, 'zip digest')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entry, = z.infolist()
        check(entry.orig_filename == 'artifact.tar' and entry.file_size <= LIMIT, 'payload')
        data = z.read(entry)
    inspect_tar(data, files)
    print('Archive', run, aid, sha, digest(data), len(data), len(files), SITE, DATA)
    return data


def consume(files):
    line = event['pull_request']['body'].splitlines()[0]
    match = re.fullmatch(r'Shadow receipt (\d+) (\d+) ([a-f0-9]{64}) ([a-f0-9]{64})', line)
    check(match, 'producer coordinates')
    rid, aid = int(match[1]), int(match[2])
    producer = api(f'actions/runs/{rid}')
    current = api(f'actions/runs/{run_id}')
    for r in (producer, current):
        check(r['repository']['id'] == r['head_repository']['id'] == RID
              and r['workflow_id'] == current['workflow_id'] and r['event'] == 'pull_request'
              and r['path'] == '.github/workflows/site-shadow.yml' and r['run_attempt'] == 1
              and r['head_sha'] == event['pull_request']['head']['sha']
              and r['head_branch'] == 'shadow/1275-site-handoff', 'wrong shadow')
    job, = api(f'actions/runs/{rid}/attempts/1/jobs')['jobs']
    check(producer['conclusion'] == 'success' and producer['updated_at'] <= current['created_at']
          and job['run_id'] == rid and job['run_attempt'] == 1 and job['name'] == 'Site handoff opened'
          and job['conclusion'] == 'success' and any(s['name'] == 'Test actual producer site'
          and s['conclusion'] == 'success' for s in job['steps']), 'producer proof')
    data = archive(rid, aid, match[3], files)
    check(digest(data) == match[4], 'inner digest')
    return data


if __name__ == '__main__':
    files = current_site()
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    run_id = int(os.environ['GITHUB_RUN_ID'])
    path = Path(os.environ['RUNNER_TEMP']) / 'artifact.tar'
    if sys.argv[1] == 'check':
        print({k: os.environ[k] for k in ('ImageOS', 'ImageVersion', 'RUNNER_OS', 'RUNNER_ARCH',
                                         'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_SHA')})
        print(sys.version, proof.command('node', '-v'), SITE, DATA, len(files))
        for exe in (sys.executable, proof.command('which', 'node').decode().strip(), 'build_dataset.py'):
            print(exe, digest(Path(exe).read_bytes()))
    elif sys.argv[1] == 'transfer':
        release_evidence()
        if event['action'] == 'opened':
            with tarfile.open(path, 'w', format=tarfile.USTAR_FORMAT) as tar:
                for name in sorted(files):
                    tar.add(Path('web') / name, arcname=name, recursive=False)
            inspect_tar(path.read_bytes(), files)
        else:
            path.write_bytes(consume(files))
    else:
        data = archive(run_id, int(os.environ['ARCHIVE_ID']), os.environ['ZIP_SHA'], files)
        check(path.read_bytes() == data, 'round trip')
