"""Exercise macOS release workflow failure propagation without Apple services."""
import hashlib
import json
import os
import plistlib
from itertools import product
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_RELEASE_NAME = "${{ steps.packaging.outputs.checkpoint_only == 'true' && 'Build and sign macOS checkpoint (no Apple submission)' || 'Build, sign, notarize, and package macOS release (legacy source)' }}"


def workflow(name):
    source = (ROOT / '.github/workflows' / name).read_text()
    if name == 'openclaw-macos-publish.yml':
        # Existing boundary tests exercise scripts at their new reusable owner.
        child = (ROOT / '.github/workflows/openclaw-macos-variant.yml').read_text().split('jobs:\n', 1)[1]
        source = source.replace('  collect_preflight_artifacts:\n', child + '  collect_preflight_artifacts:\n')
    # Shared YAML step anchors keep the legacy and split output guards identical.
    anchors = {}
    pattern = r'^      - &(\w+)\n        name: ([^\n]+)\n(.*?)(?=^      - |^  \w|\Z)'
    def record(match):
        block = f'      - name: {match[2]}\n{match[3]}'
        anchors[match[1]] = block.rstrip() + '\n'
        return block
    source = re.sub(pattern, record, source, flags=re.M | re.S)
    return re.sub(r'^      - \*(\w+)\n', lambda m: anchors[m[1]], source, flags=re.M)


def step_source(source, name):
    remainder = source.split(f'      - name: {name}\n', 1)[1]
    return re.split(r'\n(?:      - name:|  [a-z_]+:)', remainder, maxsplit=1)[0]


def step_script(source, name):
    step = step_source(source, name)
    script = step.split('        run: |\n', 1)[1]
    return '\n'.join(line[10:] for line in script.splitlines()) + '\n'


def render_expressions(value, context):
    return re.sub(r'\$\{\{ (.*?) \}\}', lambda match: context[match[1]], value)


def step_environment(source, name, context):
    header = step_source(source, name).split('        run:', 1)[0]
    return {key: render_expressions(value, context)
            for key, value in re.findall(r'^          ([A-Z_]+): (.*)$', header, re.MULTILINE)}


def recovery_helpers(root, extensions):
    """Execute real interpreters while recording the source helper's boundary."""
    scripts = root / 'scripts/lib'
    scripts.mkdir(parents=True, exist_ok=True)
    fixtures = {
        'mjs': '''import fs from 'node:fs';
const args = process.argv.slice(2);
fs.appendFileSync('helper-calls.jsonl', JSON.stringify({runtime: 'mjs', args}) + '\\n');
console.log('mjs stdout');
console.error('mjs stderr');
process.exit(Number(process.env[`HELPER_${args[0].toUpperCase()}_EXIT`] || 0));
''',
        'py': '''import json, os, sys
args = sys.argv[1:]
with open('helper-calls.jsonl', 'a') as calls:
    calls.write(json.dumps(dict(runtime='py', args=args)) + '\\n')
print('py stdout')
print('py stderr', file=sys.stderr)
sys.exit(int(os.environ.get(f'HELPER_{args[0].upper()}_EXIT', '0')))
''',
    }
    for extension in extensions:
        (scripts / f'mac-notarization-recovery.{extension}').write_text(fixtures[extension])


class MacOSWorkflowTests(unittest.TestCase):
    def test_recovery_selector_preserves_arguments_streams_and_exit_without_retry(self):
        for extensions, command, exit_code in product(
                [('mjs',), ('py',), ('mjs', 'py'), ()], ['verify', 'seal'], [0, 37]):
            with self.subTest(extensions=extensions, command=command, exit_code=exit_code), tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'source'
                root.mkdir()
                (Path(td) / 'release-tools').symlink_to(ROOT, target_is_directory=True)
                recovery_helpers(root, extensions)
                checkpoint = root / 'checkpoint with spaces'
                checkpoint.mkdir()
                manifest = checkpoint / 'manifest.json'
                manifest.write_bytes(b'{"unchanged":true}\n')
                args = [command, checkpoint.name, '', 'source sha', 'version\nline', '--flag', '*']
                result = subprocess.run(['/bin/bash', '../release-tools/scripts/run-macos-notarization-recovery.sh', *args],
                                        cwd=root, env=dict(os.environ, **{f'HELPER_{command.upper()}_EXIT': str(exit_code)}),
                                        capture_output=True, text=True)
                self.assertEqual(manifest.read_bytes(), b'{"unchanged":true}\n')
                calls = root / 'helper-calls.jsonl'
                if extensions:
                    runtime = extensions[0]
                    self.assertEqual(result.returncode, exit_code, result.stderr)
                    self.assertEqual(result.stdout, f'{runtime} stdout\n')
                    self.assertEqual(result.stderr, f'{runtime} stderr\n')
                    self.assertEqual([json.loads(line) for line in calls.read_text().splitlines()],
                                     [dict(runtime=runtime, args=args)])
                else:
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, '')
                    self.assertIn('no notarization recovery helper', result.stderr)
                    self.assertFalse(calls.exists())

    def test_both_checkpoint_preservation_steps_stop_on_helper_failure(self):
        source = workflow('openclaw-macos-variant.yml')
        for job, extensions, failure in product(
                ['build_and_sign', 'notarize_and_package'], [('mjs',), ('py',), ('mjs', 'py'), ()],
                ['', 'verify', 'seal']):
            with self.subTest(job=job, extensions=extensions, failure=failure), tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'source'
                root.mkdir()
                (Path(td) / 'release-tools').symlink_to(ROOT, target_is_directory=True)
                recovery_helpers(root, extensions)
                (root / 'package.json').write_text('{"version":"2026.8.2"}')
                git = root / 'git'
                git.write_text('#!/bin/sh\nprintf "%s\\n" ' + 'a' * 40 + '\n')
                git.chmod(0o755)
                checkpoint = root / 'dist/macos-notarization-recovery'
                checkpoint.mkdir(parents=True)
                for name in ['manifest.json', 'app.zip', 'app.dmg', 'app-submission.json',
                             'sparkle-tools.zip', 'workflow-release.json']:
                    (checkpoint / name).write_bytes(b'original checkpoint bytes\n')
                before = {path.name: path.read_bytes() for path in checkpoint.iterdir()}
                body = source.split(f'  {job}:\n', 1)[1]
                script = step_script(body, 'Preserve notarization recovery checkpoint')
                result = subprocess.run(['/bin/bash', '-e', '-o', 'pipefail', '-c', script + '\ntouch continued\n'],
                                        cwd=root, env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                 HELPER_VERIFY_EXIT='19' if failure == 'verify' else '0',
                                                 HELPER_SEAL_EXIT='23' if failure == 'seal' else '0',
                                                 RELEASE_TAG='v2026.8.2', SMOKE_TEST_ONLY='false',
                                                 GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='2', GITHUB_SHA='b' * 40),
                                        capture_output=True, text=True)
                expected_exit = 1 if not extensions else {'': 0, 'verify': 19, 'seal': 23}[failure]
                self.assertEqual(result.returncode, expected_exit, result.stderr)
                self.assertEqual((root / 'continued').exists(), expected_exit == 0)
                after = {path.name: path.read_bytes() for path in checkpoint.iterdir()}
                if not extensions or failure == 'verify':
                    self.assertEqual(after, before)
                else:
                    self.assertEqual(json.loads(after.pop('workflow-release.json')), {
                        'releaseTag': 'v2026.8.2', 'sourceSha': 'a' * 40, 'producerRunId': 123,
                        'producerRunAttempt': 2, 'producerWorkflowSha': 'b' * 40,
                        'preflightOnly': True, 'smokeTestOnly': False})
                    before.pop('workflow-release.json')
                    self.assertEqual(after, before)
                calls = root / 'helper-calls.jsonl'
                expected = [dict(runtime=extensions[0], args=['verify', 'dist/macos-notarization-recovery',
                                                            'a' * 40, '2026.8.2'])] if extensions else []
                if extensions and failure != 'verify':
                    expected.append(dict(runtime=extensions[0], args=['seal', 'dist/macos-notarization-recovery']))
                self.assertEqual([json.loads(line) for line in calls.read_text().splitlines()] if calls.exists() else [], expected)

    def test_variant_chain_has_no_sibling_build_barrier_and_collection_requires_success(self):
        # Inspect the delivered DAG, not the flattened script fixture below.
        publish = (ROOT / '.github/workflows/openclaw-macos-publish.yml').read_text()
        variant = (ROOT / '.github/workflows/openclaw-macos-variant.yml').read_text()
        caller = publish.split('  prepare_variants:\n', 1)[1].split('  collect_preflight_artifacts:', 1)[0]
        self.assertIn('uses: ./.github/workflows/openclaw-macos-variant.yml', caller)
        self.assertIn('matrix: ${{ fromJSON(needs.prepare.outputs.package_matrix) }}', caller)
        self.assertIn('variant_json: ${{ toJSON(matrix) }}', caller)
        self.assertIn('contains(fromJSON(needs.prepare.outputs.build_matrix).include.*.variant, matrix.variant)', caller)
        self.assertIn('fail-fast: false', caller)
        build, notarize = variant.split('  build_and_sign:\n', 1)[1].split('  notarize_and_package:\n', 1)
        self.assertNotRegex(build, r'(?m)^    needs:')
        self.assertIn('    needs: build_and_sign\n', notarize)
        self.assertIn("needs.build_and_sign.result == 'success' || needs.build_and_sign.result == 'skipped'", notarize)
        for job in [build, notarize]:
            self.assertIn("include: ${{ fromJSON(format('[{0}]', inputs.variant_json)) }}", job)
            self.assertIn('runs-on: xcode-27', job)
            checkout = step_source(job, 'Checkout release verification tools')
            self.assertIn('ref: ${{ github.sha }}', checkout)
            self.assertIn('path: release-tools', checkout)
            self.assertIn('persist-credentials: false', checkout)
            self.assertIn('node-version: ${{ env.NODE_VERSION }}', step_source(job, 'Setup Node.js'))
        for job, checkout in [(build, 'Checkout pinned public source'), (notarize, 'Checkout checkpoint source')]:
            self.assertIn('git -C source checkout --detach "$SOURCE_SHA"', step_script(job, checkout))
        collector = publish.split('  collect_preflight_artifacts:\n', 1)[1].split('  promote_release_artifacts:', 1)[0]
        self.assertIn('needs: [prepare, prepare_variants]', collector)
        self.assertIn("needs.prepare_variants.result == 'success'", collector)
        self.assertNotIn('  build_and_sign:', publish)
        self.assertNotIn('  notarize_and_package:', publish)

    def test_source_contract_selects_fresh_variants_and_legacy_fallback(self):
        source = workflow('openclaw-macos-publish.yml')
        script = step_script(source, 'Pin packaging source and variants')
        for supported, selector in product([False, True], ['', 'universal', 'arm64', 'x86_64', 'all']):
            with self.subTest(supported=supported, selector=selector), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / 'source/scripts').mkdir(parents=True)
                (root / 'source/scripts/package-mac-dist.sh').write_text(
                    '--checkpoint-only) CHECKPOINT_ONLY=1 ;;' if supported else '--resume-notarization) ;;')
                git = root / 'git'
                git.write_text('#!/bin/sh\nprintf "%s\\n" ' + 'a' * 40 + '\n')
                git.chmod(0o755)
                gh = root / 'gh'
                gh.write_text('#!/bin/sh\nprintf \'%s\\n\' \'{"total_count":0,"artifacts":[]}\'\n')
                gh.chmod(0o755)
                (root / 'release-tools').symlink_to(ROOT, target_is_directory=True)
                output = root / 'output'
                step_env = step_environment(source, 'Pin packaging source and variants', {
                    'github.token': 'fixture-token', 'inputs.tag': 'v2026.8.2',
                    'inputs.resume_notarization_run_id': '123' if selector else '',
                    'inputs.resume_notarization_run_attempt': '2' if selector else '',
                    'inputs.resume_notarization_variant': selector or 'universal',
                    'inputs.ignore_checkpoints': 'false', 'inputs.preflight_only': 'true',
                    'inputs.smoke_test_only': 'false', 'inputs.pretag_source_sha': '',
                    'github.ref': 'refs/heads/main',
                })
                result = subprocess.run(['bash', '-c', script], cwd=root,
                                        env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                 GITHUB_REPOSITORY='openclaw/releases',
                                                 GITHUB_OUTPUT=str(output), **step_env),
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                values = dict(line.split('=', 1) for line in output.read_text().splitlines())
                self.assertEqual(values['sha'], 'a' * 40)
                self.assertEqual(values['supported'], str(supported).lower())
                all_variants = json.loads(values['package_matrix'])['include']
                fresh = json.loads(values['build_matrix'])['include']
                self.assertEqual([v['variant'] for v in all_variants], ['universal', 'arm64', 'x86_64'])
                self.assertEqual([v['variant'] for v in fresh], [v['variant'] for v in all_variants
                                 if selector not in ['all', v['variant']]])
                self.assertEqual(values['build_needed'], 'false' if selector == 'all' else 'true')
                self.assertEqual(json.loads(values['resume_plan']), {
                    v['variant']: dict(runId='123', attempt='2', prefix='macos-notarization')
                    for v in all_variants if selector in ['all', v['variant']]})
                for variant in all_variants:
                    self.assertTrue(variant['feed_url'].endswith('/' + variant['appcast_name']))

    def test_build_packager_stops_at_checkpoint_only_when_supported(self):
        source = workflow('openclaw-macos-publish.yml')
        for step in ['Package macOS smoke-test artifacts', PACKAGE_RELEASE_NAME]:
            for supported, exit_code in product(['true', 'false'], [0, 17]):
                with self.subTest(step=step, supported=supported, exit_code=exit_code), tempfile.TemporaryDirectory() as td:
                    root = Path(td) / 'source'
                    root.mkdir()
                    (Path(td) / 'release-tools').symlink_to(ROOT, target_is_directory=True)
                    summary = Path(td) / 'summary'
                    (root / 'scripts').mkdir()
                    package = root / 'scripts/package-mac-dist.sh'
                    package.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > calls\nexit "$PACKAGE_EXIT"\n')
                    package.chmod(0o755)
                    result = subprocess.run(['bash', '-c', step_script(source, step)], cwd=root,
                                            env=dict(os.environ, CHECKPOINT_ONLY=supported, PACKAGE_EXIT=str(exit_code),
                                                     BUILD_ARCHS='arm64', GITHUB_STEP_SUMMARY=str(summary),
                                                     SKIP_NOTARIZE='1' if step == 'Package macOS smoke-test artifacts' else '0'),
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, exit_code, result.stderr)
                    self.assertEqual((root / 'calls').read_text().strip(), '--checkpoint-only' if supported == 'true' else '')

                    phase = ('build and sign checkpoint; no Apple submission' if supported == 'true'
                             else ('legacy build, ad-hoc sign and package; no Apple submission'
                                   if step == 'Package macOS smoke-test artifacts'
                                   else 'legacy build, sign, notarize and package'))
                    status = 'completed' if exit_code == 0 else 'failed (exit 17)'
                    self.assertIn(f'macOS arm64: {phase}: started', result.stdout)
                    self.assertIn(f'macOS arm64: {phase}: {status}', result.stdout)
                    self.assertEqual(summary.read_text().count('\n'), 2)
                    self.assertIn(f'{phase}: {status}', summary.read_text())

    def test_retry_consumes_original_build_attempt_and_rejects_foreign_handoff(self):
        source = workflow('openclaw-macos-publish.yml')
        script = step_script(source, 'Select immutable variant handoff')
        handoff = dict(sourceSha='a' * 40, supported=True, mode='checkpoint', runId='123', attempt='1')
        cases = [({}, True), ({'runId': '999'}, False), ({'attempt': '3'}, False),
                 ({'attempt': '0'}, False), ({'attempt': '../1'}, False),
                 ({'sourceSha': 'b' * 40}, False), ({'sourceSha': 'main'}, False),
                 ({'supported': False}, False), ({'mode': 'legacy'}, False), ({'mode': 'manual'}, False)]
        for variant, (changes, accepted) in product(['universal', 'arm64', 'x86_64'], cases):
            with self.subTest(variant=variant, changes=changes), tempfile.TemporaryDirectory() as td:
                output = Path(td) / 'output'
                env = dict(os.environ, HANDOFF=json.dumps(handoff | changes), EXPECTED_SOURCE_SHA='a' * 40,
                           CHECKPOINT_SUPPORTED='true', RESUME_PLAN='{}', ARTIFACT_VARIANT=variant,
                           GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='2', GITHUB_OUTPUT=str(output))
                result = subprocess.run(['bash', '-c', script], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, accepted, result.stderr)
                self.assertEqual(output.exists(), accepted)
                if accepted:
                    values = dict(line.split('=', 1) for line in output.read_text().splitlines())
                    self.assertEqual(values['attempt'], '1')
                    self.assertEqual(values['artifact_prefix'], 'macos-signed')
                    self.assertEqual(values['needs_signing'], 'false')
                    self.assertEqual(values['complete'], 'true')

    def test_manual_recovery_bypasses_build_handoff_and_limits_legacy_signing(self):
        source = workflow('openclaw-macos-publish.yml')
        script = step_script(source, 'Select immutable variant handoff')
        for supported, variant in product([False, True], ['universal', 'arm64', 'x86_64']):
            with self.subTest(supported=supported, variant=variant), tempfile.TemporaryDirectory() as td:
                output = Path(td) / 'output'
                env = dict(os.environ, HANDOFF='', EXPECTED_SOURCE_SHA='a' * 40,
                           CHECKPOINT_SUPPORTED=str(supported).lower(),
                           RESUME_PLAN=json.dumps({v: dict(runId='789', attempt='4', prefix='macos-notarization')
                                                   for v in ['universal', 'arm64', 'x86_64']}),
                           ARTIFACT_VARIANT=variant,
                           GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='1', GITHUB_OUTPUT=str(output))
                result = subprocess.run(['bash', '-c', script], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                values = dict(line.split('=', 1) for line in output.read_text().splitlines())
                self.assertEqual(values['run_id'], '789')
                self.assertEqual(values['attempt'], '4')
                self.assertEqual(values['artifact_prefix'], 'macos-notarization')
                self.assertEqual(values['needs_signing'], str(not supported).lower())
        for name in ['Import Developer ID certificate', 'Resolve signing identity']:
            self.assertIn("steps.packaging.outputs.needs_signing == 'true'", step_source(source, name))
        self.assertIn("steps.packaging.outputs.complete == 'true' && !inputs.smoke_test_only",
                      step_source(source, 'Write notary and Sparkle key files'))
        # Artifact admission executes only trusted release-ops tooling; candidate
        # build and packaging processes never receive the public write credential.
        for name in ['Build and verify release contents',
                     PACKAGE_RELEASE_NAME]:
            self.assertNotIn('OPENCLAW_PUBLIC_REPO_RELEASE_TOKEN', step_source(source, name))
        self.assertIn("inputs.build_needed", source.split('  build_and_sign:', 1)[1])

    def test_resume_plan_selects_only_its_variant_and_validates_prefix(self):
        source = workflow('openclaw-macos-publish.yml')
        name = 'Select immutable variant handoff'
        self.assertIn('RESUME_PLAN: ${{ inputs.resume_plan }}', step_source(source, name))
        handoff = dict(sourceSha='a' * 40, supported=True, mode='checkpoint', runId='123', attempt='1')
        cases = [('arm64', 'macos-signed', '999', True),
                 ('arm64', 'macos-notarization', '999', True), ('arm64', 'other', '123', False),
                 ('universal', 'macos-signed', '123', True), ('universal', 'macos-signed', '999', False)]
        for variant, prefix, run_id, accepted in cases:
            with self.subTest(variant=variant, prefix=prefix, run_id=run_id), tempfile.TemporaryDirectory() as td:
                output = Path(td) / 'output'
                env = dict(os.environ, HANDOFF=json.dumps(handoff | {'runId': run_id}), EXPECTED_SOURCE_SHA='a' * 40,
                           CHECKPOINT_SUPPORTED='true', ARTIFACT_VARIANT=variant,
                           RESUME_PLAN=json.dumps({'arm64': dict(runId='789', attempt='4', prefix=prefix)}),
                           GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='2', GITHUB_OUTPUT=str(output))
                result = subprocess.run(['bash', '-c', step_script(source, name)], env=env,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, accepted, result.stderr)
                self.assertEqual(output.exists(), accepted)
                if accepted:
                    values = dict(line.split('=', 1) for line in output.read_text().splitlines())
                    manual = variant == 'arm64'
                    self.assertEqual(values['manual'], str(manual).lower())
                    self.assertEqual(values['artifact_prefix'], prefix if manual else 'macos-signed')
                    self.assertEqual(values['run_id'], '789' if manual else '123')
                    self.assertEqual(values['attempt'], '4' if manual else '1')

    def test_resume_indexes_follow_checkpoints_with_exact_provenance(self):
        source = workflow('openclaw-macos-publish.yml')
        prepare = source.split('  prepare:', 1)[1].split('  build_and_sign:', 1)[0]
        self.assertIn('    permissions:\n      actions: read\n      contents: read', prepare)
        self.assertIn('build_needed: ${{ steps.source.outputs.build_needed }}', prepare)
        self.assertIn('resume_plan: ${{ steps.source.outputs.resume_plan }}', prepare)
        self.assertRegex(source, r'ignore_checkpoints:\n        description: [^\n]+\n'
                                r'        required: true\n        default: false\n        type: boolean')
        build = source.split('  build_and_sign:', 1)[1].split('  notarize_and_package:', 1)[0]
        self.assertIn("if: ${{ inputs.build_needed }}",
                      build)
        for job, variant, prefix in product(['build_and_sign', 'notarize_and_package'],
                                            ['universal', 'arm64', 'x86_64'],
                                            ['macos-signed', 'macos-notarization']):
            with self.subTest(job=job, variant=variant, prefix=prefix), tempfile.TemporaryDirectory() as td:
                body = re.split(r'\n  \w+:', source.split(f'  {job}:', 1)[1], maxsplit=1)[0]
                names = re.findall(r'^      - name: (.+)$', body, re.M)
                offset = names.index('Upload notarization recovery checkpoint')
                self.assertEqual(names[offset + 1:offset + 3], ['Write resume index', 'Upload resume index'])
                suffix = '' if variant == 'universal' else f'-{variant}'
                context = {'inputs.tag': 'v2026.8.2', 'matrix.variant': variant, 'matrix.artifact_suffix': suffix,
                           'steps.packaging.outputs.source_sha': 'a' * 40,
                           "steps.packaging.outputs.checkpoint_only == 'true' && 'macos-signed' || 'macos-notarization'": prefix,
                           'github.run_id': '123', 'github.run_attempt': '2'}
                for name in ['Write resume index', 'Upload resume index']:
                    self.assertIn("if: ${{ always() && steps.recovery_checkpoint.outcome == 'success' && !inputs.smoke_test_only }}",
                                  step_source(body, name))
                upload = step_source(body, 'Upload resume index')
                for value in ['uses: actions/upload-artifact@v7', 'overwrite: true', 'retention-days: 30',
                              'if-no-files-found: error', 'path: ${{ runner.temp }}/macos-resume/resume.json']:
                    self.assertIn(value, upload)
                index_name = re.search(r'^          name: (.+)$', upload, re.M)[1]
                self.assertEqual(render_expressions(index_name, context), f'macos-resume-v2026.8.2-{variant}-' + 'a' * 40)
                checkpoint = re.search(r'^          name: (.+)$',
                                       step_source(body, 'Upload notarization recovery checkpoint'), re.M)[1]
                env = dict(os.environ, RUNNER_TEMP=td, GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='2', GITHUB_SHA='b' * 40,
                           **step_environment(body, 'Write resume index', context))
                result = subprocess.run(['bash', '-c', step_script(body, 'Write resume index')], env=env,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads((Path(td) / 'macos-resume/resume.json').read_text()), {
                    'schemaVersion': 1, 'releaseTag': 'v2026.8.2', 'variant': variant, 'sourceSha': 'a' * 40,
                    'checkpointArtifact': render_expressions(checkpoint, context), 'artifactPrefix': prefix,
                    'producerRunId': 123, 'producerRunAttempt': 2, 'producerWorkflowSha': 'b' * 40})

    def test_capture_provenance_uses_each_variant_step_environment(self):
        source = workflow('openclaw-macos-publish.yml')
        name = 'Capture release provenance'
        for variant in ['universal', 'arm64', 'x86_64']:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                subprocess.run(['git', 'init', '-q', 'source'], cwd=root, check=True)
                subprocess.run(['git', '-C', 'source', '-c', 'user.name=Test',
                                '-c', 'user.email=test@example.invalid',
                                '-c', 'commit.gpgsign=false', 'commit', '--allow-empty',
                                '-qm', 'fixture'], cwd=root, check=True)
                source_sha = subprocess.check_output(
                    ['git', '-C', 'source', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
                output = root / 'output'
                env = {key: value for key, value in os.environ.items()
                       if key not in ['ARTIFACT_VARIANT', 'RELEASE_TAG']}
                env.update(RUNNER_TEMP=td, GITHUB_OUTPUT=str(output))
                env.update(step_environment(source, name, {
                    'inputs.tag': 'v2026.8.2', 'matrix.variant': variant}))
                result = subprocess.run(['/bin/bash', '-e', '-o', 'pipefail', '-c',
                                         step_script(source, name)], cwd=root, env=env,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                artifact_dir = root / 'source' / 'dist'
                self.assertEqual({path.name: path.read_text() for path in artifact_dir.iterdir()}, {
                    f'release-tag-{variant}.txt': 'v2026.8.2\n',
                    f'release-sha-{variant}.txt': f'{source_sha}\n',
                })
                # The packaged outputs live in the same directory, so the variant artifact stays flat.
                self.assertEqual(output.read_text(), 'dir=source/dist\n')
                # Packaging may rebuild the JS bundle and clean dist/, so provenance is written only
                # after every packaging step and before the artifact upload (run 35969970230).
                for job, packagers in [
                    ('build_and_sign', ['Package macOS smoke-test artifacts',
                                        PACKAGE_RELEASE_NAME]),
                    ('notarize_and_package', ['Resume notarization and package macOS artifacts']),
                ]:
                    body = source.split(f'  {job}:\n', 1)[1].split('\n  collect_preflight_artifacts:', 1)[0]
                    order = [body.index(f'      - name: {step}\n') for step in [
                        *packagers, name, 'Upload packaged macOS artifacts']]
                    self.assertEqual(order, sorted(order))
                self.assertIn('ZIP_PATH="source/dist/', step_script(source, 'Resolve packaged file paths'))

    def test_generated_appcast_keeps_bytes_and_variant_name(self):
        source = workflow('openclaw-macos-publish.yml')
        name = 'Generate signed appcast artifact'
        for variant, suffix in [('universal', ''), ('arm64', '-arm64'),
                                ('x86_64', '-x86_64')]:
            for fail in [False, True]:
                with self.subTest(variant=variant, fail=fail), tempfile.TemporaryDirectory() as td:
                    root = Path(td)
                    scripts = root / 'scripts'
                    scripts.mkdir()
                    generator = scripts / 'make_appcast.sh'
                    generator.write_text('''#!/bin/bash
set -euo pipefail
printf '%s\\n' "$@" "$SPARKLE_DOWNLOAD_URL_PREFIX" "$SPARKLE_RELEASE_VERSION" > calls
if [[ "$FAIL_GENERATOR" == 1 ]]; then exit 31; fi
printf '%s\\n' '<rss>fixture signed enclosure</rss>' > appcast.xml
''')
                    generator.chmod(0o755)
                    appcast_name = f'appcast{suffix}.xml'
                    feed_url = f'https://raw.githubusercontent.com/openclaw/openclaw/main/{appcast_name}'
                    context = {'inputs.tag': 'v2026.8.2',
                               'steps.package_version.outputs.value': '2026.8.2',
                               'matrix.artifact_suffix': suffix, 'matrix.feed_url': feed_url,
                               'matrix.appcast_name': appcast_name}
                    env = dict(os.environ, FAIL_GENERATOR='1' if fail else '0')
                    env.update(step_environment(source, name, context))
                    result = subprocess.run(['/bin/bash', '-e', '-o', 'pipefail', '-c',
                                             render_expressions(step_script(source, name), context)],
                                            cwd=root, env=env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 31 if fail else 0, result.stderr)
                    self.assertEqual((root / 'calls').read_text().splitlines(), [
                        f'dist/OpenClaw-2026.8.2{suffix}.zip', feed_url,
                        'https://github.com/openclaw/openclaw/releases/download/v2026.8.2/',
                        '2026.8.2',
                    ])
                    self.assertEqual(sorted(path.name for path in root.glob('appcast*.xml')),
                                     [] if fail else [appcast_name])
                    if not fail:
                        self.assertEqual((root / appcast_name).read_bytes(),
                                         b'<rss>fixture signed enclosure</rss>\n')

    def test_variant_collector_requires_all_assets_and_matching_provenance(self):
        script = step_script(workflow('openclaw-macos-publish.yml'),
                             'Verify complete macOS artifact set')
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            collected = root / 'collected-artifacts'
            collected.mkdir()
            version = '2026.8.2'
            source_sha = 'a' * 40
            for variant, suffix in [('universal', ''), ('arm64', '-arm64'),
                                    ('x86_64', '-x86_64')]:
                for extension in ['zip', 'dmg', 'dSYM.zip']:
                    (collected / f'OpenClaw-{version}{suffix}.{extension}').touch()
                (collected / f'release-tag-{variant}.txt').write_text(f'v{version}\n')
                (collected / f'release-sha-{variant}.txt').write_text(f'{source_sha}\n')
            result = subprocess.run(['bash', '-c', script], cwd=root,
                                    env=dict(os.environ, RELEASE_TAG=f'v{version}'),
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((collected / 'release-sha.txt').read_text(), f'{source_sha}\n')
            (collected / 'release-sha-x86_64.txt').write_text(f'{"b" * 40}\n')
            mismatch = subprocess.run(['bash', '-c', script], cwd=root,
                                      env=dict(os.environ, RELEASE_TAG=f'v{version}'),
                                      capture_output=True, text=True)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn('built from different source commits', mismatch.stderr)
            (collected / f'OpenClaw-{version}-x86_64.zip').unlink()
            partial = subprocess.run(['/bin/bash', '-c', script], cwd=root,
                                     env=dict(os.environ, RELEASE_TAG=f'v{version}'),
                                     capture_output=True, text=True)
            self.assertNotEqual(partial.returncode, 0)
            self.assertIn('Missing macOS artifact variant:', partial.stderr)

    def test_release_build_is_owned_by_validation_before_metadata(self):
        publish = workflow('openclaw-macos-publish.yml')
        metadata = step_source(publish, 'Validate release tag and package metadata')
        self.assertIn('OPENCLAW_NPM_RELEASE_CHECK_COMMAND_TIMEOUT_MS: "900000"',
                      metadata.split('        run:', 1)[0])
        # The validation phase ends where packaging begins; provenance is captured after packaging.
        phase = publish.split('      - name: Release packaging guards\n', 1)[1].split('      - name: Package macOS smoke-test artifacts\n', 1)[0]
        steps = phase.split('      - name: ')[1:]
        for fail, expected in [(False, ['release:check', 'release:openclaw:npm:check']),
                               (True, ['release:check'])]:
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                pnpm = root / 'pnpm'
                pnpm.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
command = sys.argv[1]
with open('calls', 'a') as calls:
    calls.write(json.dumps({'command': command, 'heap': os.environ.get('NODE_OPTIONS')}) + '\\n')
if command in ('build', 'release:check'):
    if command == 'release:check' and os.environ['FAIL_BUILD'] == '1':
        sys.exit(23)
    pathlib.Path('dist/control-ui').mkdir(parents=True, exist_ok=True)
    pathlib.Path('dist/control-ui/index.html').write_text('built')
if command == 'release:openclaw:npm:check' and not pathlib.Path('dist/control-ui/index.html').exists():
    sys.exit(24)
''')
                pnpm.chmod(0o755)
                git = root / 'git'
                git.write_text('#!/bin/sh\nif [ "$1" = rev-parse ]; then printf "%040d\\n" 1; fi\n')
                git.chmod(0o755)
                result_code = 0
                for step in steps:
                    run = step.split('        run: ', 1)[1]
                    script = ('\n'.join(line[10:] for line in run.splitlines()[1:])
                              if run.startswith('|\n') else run.splitlines()[0])
                    heap = re.search(r'NODE_OPTIONS: (.+)', step)
                    result = subprocess.run(['bash', '-c', script], cwd=root, capture_output=True, text=True,
                                            env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                     NODE_OPTIONS=heap.group(1) if heap else '',
                                                     FAIL_BUILD='1' if fail else '0', RELEASE_TAG='v2026.8.2',
                                                     PUBLIC_RELEASE_BRANCH='release/2026.8.2', RUNNER_TEMP=td,
                                                     PREPARED_PACKAGE_RUN_ID='',
                                                     ALLOW_LATE_CALVER_RECOVERY='false'))
                    result_code = result.returncode
                    if result_code:
                        break
                calls = [json.loads(line) for line in (root / 'calls').read_text().splitlines()] if (root / 'calls').exists() else []
                self.assertEqual([call['command'] for call in calls], expected)
                self.assertEqual(result_code, 23 if fail else 0)
                if calls:
                    self.assertEqual(calls[0]['heap'], '--max-old-space-size=8192')

    def test_appcast_pr_includes_original_promotion_evidence(self):
        script = step_script(workflow('openclaw-macos-publish.yml'), 'Open stable appcast pull request')
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'promoted-artifacts').mkdir()
            (root / 'promoted-artifacts/release-sha.txt').write_text('a' * 40 + '\n')
            files = {}
            for variant in ['universal', 'arm64', 'x86_64']:
                for kind in ['appcast', 'zip']:
                    target = root / f'{variant}.{kind}'
                    target.write_text(f'prepared {variant} {kind} bytes\n')
                    files[f'{variant.upper()}_{kind.upper()}'] = str(target)
            scripts = root / 'release-tools/scripts'
            scripts.mkdir(parents=True)
            (scripts / 'update-macos-appcast.py').write_text(
                'import os, pathlib, sys\n'
                'pathlib.Path(os.environ["CAPTURE"]).write_text(pathlib.Path(sys.argv[1]).read_text())\n')
            capture = root / 'body.md'
            result = subprocess.run(['/bin/bash', '-c', script], cwd=root,
                env=dict(os.environ, GH_TOKEN='fixture-token', RELEASE_TAG='v2026.8.2', VERSION='2026.8.2',
                         OPENCLAW_REPOSITORY='openclaw/openclaw', GITHUB_REPOSITORY='openclaw/releases',
                         GITHUB_RUN_ID='300', GITHUB_RUN_ATTEMPT='2',
                         PREFLIGHT_RUN_ID='100', VALIDATE_RUN_ID='200', CAPTURE=str(capture), **files),
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            body = capture.read_text()
            for heading in ['What Problem This Solves', 'Why This Change Was Made', 'User Impact', 'Evidence']:
                self.assertIn(f'## {heading}\n', body)
            for reference in ['actions/runs/100', 'actions/runs/200', 'actions/runs/300/attempts/2', 'a' * 40]:
                self.assertIn(reference, body)
            for target in files.values():
                digest = hashlib.sha256(Path(target).read_bytes()).hexdigest()
                self.assertIn(f'{digest}  {target}', body)
            self.assertIn('Public main feed readback remains pending', body)
            self.assertIn('not independent cryptographic verification', body)

    def test_app_tokens_are_scoped_per_job_and_minted_after_expensive_work(self):
        source = workflow('openclaw-macos-publish.yml')
        read = step_source(source, 'Mint prepared package read token')
        write = step_source(source, 'Mint macOS publication token')
        for token in [read, write]:
            self.assertIn('actions/create-github-app-token@64ab729a6294000f5aa4a4bc0b73d1f32bc45510', token)
            self.assertIn('owner: openclaw', token)
            self.assertIn('repositories: openclaw', token)
            self.assertNotIn('skip-token-revoke', token)
        self.assertIn('permission-actions: read', read)
        self.assertNotIn('permission-contents:', read)
        self.assertNotIn('permission-pull-requests:', read)
        self.assertIn('permission-contents: write', write)
        self.assertIn('permission-pull-requests: write', write)
        self.assertNotIn('permission-actions:', write)
        self.assertLess(source.index('name: Install dependencies'), source.index('name: Mint prepared package read token'))
        self.assertLess(source.index('name: Mint prepared package read token'), source.index('name: Download verified prepared package'))
        self.assertLess(source.index('name: Upload packaged macOS artifacts'), source.index('name: Mint macOS publication token'))
        self.assertLess(source.index('name: Mint macOS publication token'), source.index('name: Ensure matching GitHub release exists'))
        self.assertNotIn('secrets.OPENCLAW_PUBLIC_REPO_RELEASE_TOKEN', source)
        for name in ['Verify preflight run metadata', 'Verify validate run metadata']:
            self.assertIn('GH_TOKEN: ${{ github.token }}', step_source(source, name))
        rejection = step_source(source, 'Forbid prepared packages in smoke mode')
        self.assertIn("inputs.smoke_test_only && inputs.prepared_package_run_id != ''", rejection)
        result = subprocess.run(['/bin/bash', '-c', step_script(source, 'Forbid prepared packages in smoke mode')],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires a signed preflight', result.stderr)

    def test_appcast_retention_and_promotion_reject_stale_or_mismatched_artifacts(self):
        build, promote = workflow('openclaw-macos-publish.yml').split('  promote_release_artifacts:', 1)
        cases = [({}, True), ({'version': '2026.8.1'}, False),
                 ({'build': '202608010'}, False), ({'url_tag': 'v2026.8.1'}, False),
                 ({'length': '1'}, False), ({'signature': ''}, False),
                 ({'bundle_version': '2026.8.1'}, False)]
        for stage, source, directory in [('retention', build, 'source'), ('promotion', promote, 'promoted-appcast')]:
            script = step_script(source, 'Resolve appcast path')
            for changes, accepted in cases:
                with self.subTest(stage=stage, changes=changes), tempfile.TemporaryDirectory() as td:
                    root = Path(td)
                    (root / directory).mkdir()
                    (root / 'release-tools').symlink_to(ROOT, target_is_directory=True)
                    values = dict(version='2026.8.2', build='202608020', url_tag='v2026.8.2',
                                  signature='fixture-signature', bundle_version='2026.8.2') | changes
                    variants = [('universal', '', 'appcast.xml')]
                    if stage == 'promotion':
                        variants += [('arm64', '-arm64', 'appcast-arm64.xml'),
                                     ('x86_64', '-x86_64', 'appcast-x86_64.xml')]
                    packages = {}
                    for variant, suffix, appcast_name in variants:
                        package = root / f'OpenClaw-2026.8.2{suffix}.zip'
                        feed = f'https://raw.githubusercontent.com/openclaw/openclaw/main/{appcast_name}'
                        with zipfile.ZipFile(package, 'w') as archive:
                            archive.writestr('OpenClaw.app/Contents/Info.plist', plistlib.dumps({
                                'CFBundleShortVersionString': values['bundle_version'],
                                'CFBundleVersion': '202608020', 'SUFeedURL': feed}))
                        length = values.get('length', str(package.stat().st_size))
                        (root / directory / appcast_name).write_text(f'''<rss xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle"><channel><item>
                            <sparkle:shortVersionString>{values['version']}</sparkle:shortVersionString>
                            <sparkle:version>{values['build']}</sparkle:version>
                            <enclosure url="https://github.com/openclaw/openclaw/releases/download/{values['url_tag']}/{package.name}"
                              length="{length}" sparkle:edSignature="{values['signature']}"/>
                            </item></channel></rss>''')
                        packages[variant] = package
                    package = packages['universal']
                    env = dict(os.environ, RELEASE_TAG='v2026.8.2',
                               OPENCLAW_REPOSITORY='openclaw/openclaw', ZIP_PATH=str(package),
                               APPCAST_NAME='appcast.xml', ARTIFACT_VARIANT='universal',
                               UNIVERSAL_ZIP=str(packages['universal']),
                               ARM64_ZIP=str(packages.get('arm64', package)),
                               X86_64_ZIP=str(packages.get('x86_64', package)),
                               GITHUB_OUTPUT=str(root / 'output'))
                    result = subprocess.run(['bash', '-c', script], cwd=root,
                                            env=env,
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode == 0, accepted, result.stderr)
                    self.assertEqual((root / 'output').exists(), accepted)

    def test_notarization_recovery_requires_main_signed_preflight_and_exact_attempt(self):
        script = step_script(workflow('openclaw-macos-publish.yml'), 'Validate notarization recovery inputs')
        valid = dict(RESUME_RUN_ID='123', RESUME_RUN_ATTEMPT='2', PREFLIGHT_ONLY='true',
                     SMOKE_TEST_ONLY='false', WORKFLOW_REF='refs/heads/main', RESUME_VARIANT='universal')
        for changes, accepted in [({}, True), ({'RESUME_RUN_ID': ''}, False),
                                  ({'RESUME_RUN_ATTEMPT': ''}, False),
                                  ({'RESUME_RUN_ATTEMPT': '0'}, False),
                                  ({'RESUME_RUN_ID': '../123'}, False),
                                  ({'PREFLIGHT_ONLY': 'false'}, False),
                                  ({'SMOKE_TEST_ONLY': 'true'}, False),
                                  ({'WORKFLOW_REF': 'refs/heads/feature'}, False),
                                  ({'RESUME_VARIANT': 'arm64'}, True),
                                  ({'RESUME_VARIANT': 'x86_64'}, True),
                                  ({'RESUME_VARIANT': 'all'}, True),
                                  ({'RESUME_VARIANT': '../arm64'}, False),
                                  ({'RESUME_RUN_ID': '', 'RESUME_RUN_ATTEMPT': '',
                                    'RESUME_VARIANT': 'all'}, False),
                                  ({'RESUME_RUN_ID': '', 'RESUME_RUN_ATTEMPT': ''}, True)]:
            with self.subTest(changes=changes):
                result = subprocess.run(['bash', '-c', script], env=dict(os.environ, **(valid | changes)),
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, accepted, result.stderr)

    def test_recovery_rejects_wrong_workflow_attempt_or_successful_producer(self):
        script = step_script(workflow('openclaw-macos-publish.yml'), 'Verify notarization checkpoint producer')
        producer = dict(id=123, run_attempt=2, path='.github/workflows/openclaw-macos-publish.yml',
                        head_branch='main', head_sha='a' * 40, event='workflow_dispatch',
                        status='completed', conclusion='failure', repository={'full_name': 'openclaw/releases'})
        for changes, accepted in [({}, True), ({'conclusion': 'cancelled'}, True),
                                  ({'conclusion': 'success'}, False), ({'run_attempt': 1}, False),
                                  ({'head_branch': 'feature'}, False), ({'path': 'untrusted.yml'}, False),
                                  ({'repository': {'full_name': 'other/releases'}}, False),
                                  ({'status': 'in_progress'}, False), ({'id': 456}, False),
                                  ({'event': 'pull_request'}, False)]:
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                gh = root / 'gh'
                gh.write_text('#!/usr/bin/env python3\nimport os\nprint(os.environ["PRODUCER"])\n')
                gh.chmod(0o755)
                env = dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}', RUNNER_TEMP=td,
                           GITHUB_REPOSITORY='openclaw/releases', RESUME_RUN_ID='123', MANUAL_RECOVERY='true',
                           RESUME_RUN_ATTEMPT='2', PRODUCER=json.dumps(producer | changes))
                result = subprocess.run(['bash', '-c', script], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, accepted, result.stderr)

    def test_recovery_calls_resume_without_reentering_build_steps(self):
        publish = workflow('openclaw-macos-publish.yml')
        packaging = 'Resume notarization and package macOS artifacts'
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'source'
            root.mkdir()
            (Path(td) / 'release-tools').symlink_to(ROOT, target_is_directory=True)
            (root / 'scripts').mkdir()
            package = root / 'scripts/package-mac-dist.sh'
            package.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > calls\nexit "$PACKAGE_EXIT"\n')
            package.chmod(0o755)
            for exit_code, smoke in product(['0', '17'], ['0', '1']):
                result = subprocess.run(['bash', '-c', step_script(publish, packaging)], cwd=root,
                                        env=dict(os.environ, PACKAGE_EXIT=exit_code, BUILD_ARCHS='x86_64', SKIP_NOTARIZE=smoke), capture_output=True, text=True)
                self.assertEqual(result.returncode, int(exit_code), result.stderr)
                self.assertEqual((root / 'calls').read_text(), '--resume-notarization\n')
                status = 'completed' if exit_code == '0' else 'failed (exit 17)'
                phase = ('resume notarization and package; no compilation' if smoke == '0'
                         else 'package smoke checkpoint; no Apple submission or compilation')
                self.assertIn(f'macOS x86_64: {phase}: {status}', result.stdout)
        consumer = publish.split('  notarize_and_package:\n', 1)[1].split('  collect_preflight_artifacts:', 1)[0]
        self.assertEqual(step_script(consumer, 'Show image toolchain'),
                         step_script(publish, 'Show image toolchain'))
        for name in ['Checkout submodules (retry)', 'Setup pnpm', 'Install dependencies',
                     'Prepare Apple Mermaid assets', 'Cache SwiftPM', 'Release packaging guards',
                     'Build and verify release contents', 'Validate release tag and package metadata']:
            self.assertNotIn(f'name: {name}\n', consumer)
        for name in ['Verify notarization checkpoint producer', 'Download notarization checkpoint',
                     'Verify notarization checkpoint release binding', 'Restore checkpointed Sparkle tools']:
            step = step_source(consumer, name)
            self.assertIn("if: ${{ steps.packaging.outputs.complete == 'true' }}", step)
            self.assertNotIn('continue-on-error', step)
        self.assertIn("steps.recovery_verified.outcome == 'success'", step_source(consumer, 'Preserve notarization recovery checkpoint'))
        self.assertIn("environment: ${{ !inputs.smoke_test_only && 'mac-release' || '' }}", consumer)

    def test_recovery_artifact_names_match_existing_variant_checkpoints(self):
        publish = workflow('openclaw-macos-publish.yml')
        for variant, suffix in [('universal', ''), ('arm64', '-arm64'), ('x86_64', '-x86_64')]:
            for prefix in ['macos-notarization', 'macos-signed']:
                with self.subTest(variant=variant, prefix=prefix):
                    context = {'inputs.tag': 'v2026.8.2', 'matrix.artifact_suffix': suffix,
                               'steps.packaging.outputs.run_id': '123', 'steps.packaging.outputs.attempt': '2',
                               'steps.packaging.outputs.artifact_prefix': prefix,
                               "steps.packaging.outputs.checkpoint_only == 'true' && 'macos-signed' || 'macos-notarization'": prefix,
                               'github.run_id': '123', 'github.run_attempt': '2'}
                    for step in ['Download notarization checkpoint', 'Upload notarization recovery checkpoint']:
                        name = re.search(r'^          name: (.+)$', step_source(publish, step), re.MULTILINE)[1]
                        self.assertEqual(render_expressions(name, context), f'{prefix}-v2026.8.2{suffix}-123-2')
        download = step_source(publish, 'Download notarization checkpoint')
        self.assertIn('run-id: ${{ steps.packaging.outputs.run_id }}', download)
        self.assertNotIn('pattern:', download)
        self.assertNotIn('overwrite:', step_source(publish, 'Upload notarization recovery checkpoint'))
        # A consumer rerun also reruns its collector. Replace final outputs,
        # while the source/attempt-bound checkpoint above remains immutable.
        collector = publish.split('  collect_preflight_artifacts:', 1)[1].split('  promote_release_artifacts:', 1)[0]
        for name in ['Upload complete macOS preflight artifact', 'Upload complete macOS smoke artifact',
                     'Upload complete appcast artifact']:
            self.assertIn('overwrite: true', step_source(collector, name))

    def test_checkpoint_binding_fails_before_packager_for_wrong_release_or_source(self):
        script = step_script(workflow('openclaw-macos-publish.yml'), 'Verify notarization checkpoint release binding')
        source_sha = 'b' * 40
        producer = dict(id=123, run_attempt=2, head_sha='a' * 40)
        envelope = dict(releaseTag='v2026.8.2', sourceSha=source_sha, producerRunId=123,
                        producerRunAttempt=2, producerWorkflowSha='a' * 40,
                        preflightOnly=True, smokeTestOnly=False)
        manifest = dict(schemaVersion=1, sourceSha=source_sha, version='2026.8.2',
                        skipDmg=False, skipDsym=False)
        cases = [({}, {}, '', True), ({'releaseTag': 'v2026.8.1'}, {}, '', False),
                 ({'producerRunId': 456}, {}, '', False), ({'producerRunAttempt': 1}, {}, '', False),
                 ({'producerWorkflowSha': 'c' * 40}, {}, '', False),
                 ({'smokeTestOnly': True}, {}, '', False), ({}, {'sourceSha': 'c' * 40}, '', False),
                 ({}, {'version': '2026.8.1'}, '', False), ({}, {'skipDmg': True}, '', False),
                 ({}, {}, 'wrong-feed', False), ({}, {}, 'missing-plist', False),
                 ({}, {}, 'missing-checkpoint', False), ({}, {}, 'missing-app', False),
                 ({}, {}, 'hash-rejection', False), ({}, {}, 'no-resume-interface', False)]
        for variant, extensions, (envelope_changes, manifest_changes, failure, accepted) in product(
                ['universal', 'arm64', 'x86_64'], [('mjs',), ('py',), ('mjs', 'py'), ()], cases):
            with self.subTest(variant=variant, envelope=envelope_changes, manifest=manifest_changes,
                              failure=failure, extensions=extensions), tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'source'
                root.mkdir()
                (Path(td) / 'release-tools').symlink_to(ROOT, target_is_directory=True)
                recovery_helpers(root, extensions)
                accepted = accepted and bool(extensions)
                package = root / 'scripts/package-mac-dist.sh'
                interface = '' if failure == 'no-resume-interface' else '# --resume-notarization\n'
                package.write_text(f'#!/bin/sh\n{interface}touch packager-called\n')
                package.chmod(0o755)
                # The core helper owns SHA-256 verification. Its rejection must
                # propagate before the workflow reads metadata or calls packaging.
                (root / 'package.json').write_text(json.dumps({'version': '2026.8.2'}))
                checkpoint = root / 'dist/macos-notarization-recovery'
                checkpoint.mkdir(parents=True)
                # Keep the existing envelope format, including universal checkpoints
                # produced before variant selection; no new variant field is required.
                (checkpoint / 'workflow-release.json').write_text(json.dumps(envelope | envelope_changes))
                if failure != 'missing-checkpoint':
                    (checkpoint / 'manifest.json').write_text(json.dumps(manifest | manifest_changes))
                suffix = '' if variant == 'universal' else f'-{variant}'
                feed = f'https://raw.githubusercontent.com/openclaw/openclaw/main/appcast{suffix}.xml'
                if failure != 'missing-app':
                    with zipfile.ZipFile(checkpoint / 'app.zip', 'w') as archive:
                        if failure != 'missing-plist':
                            archive.writestr('OpenClaw.app/Contents/Info.plist', plistlib.dumps({
                                'SUFeedURL': 'https://example.invalid/wrong-feed.xml' if failure == 'wrong-feed' else feed,
                            }))
                (checkpoint / 'app-submission.json').write_text(json.dumps({
                    'submissionId': '11111111-2222-4333-8444-555555555555'}))
                before = {path.name: path.read_bytes() for path in checkpoint.iterdir()}
                (root / 'notarization-producer.json').write_text(json.dumps(producer))
                git = root / 'git'
                git.write_text(f'#!/bin/sh\nif [ "$1" = rev-parse ]; then echo {source_sha}; fi\n')
                git.chmod(0o755)
                result = subprocess.run(['/bin/bash', '-e', '-o', 'pipefail', '-c',
                                         script + '\nscripts/package-mac-dist.sh --resume-notarization\n'], cwd=root,
                                        env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                 RUNNER_TEMP=str(root), RELEASE_TAG='v2026.8.2',
                                                 PRETAG_SOURCE_SHA='', SMOKE_TEST_ONLY='false', MANUAL_RECOVERY='true',
                                                 EXPECTED_FEED_URL=feed,
                                                 HELPER_VERIFY_EXIT='19' if failure == 'hash-rejection' else '0',
                                                 PUBLIC_RELEASE_BRANCH='release/2026.8.2'),
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, accepted, result.stderr)
                self.assertEqual((root / 'packager-called').exists(), accepted)
                self.assertEqual({path.name: path.read_bytes() for path in checkpoint.iterdir()}, before)
                calls = root / 'helper-calls.jsonl'
                if accepted or (extensions and failure == 'hash-rejection'):
                    self.assertEqual([json.loads(line) for line in calls.read_text().splitlines()], [
                        dict(runtime=extensions[0], args=['verify', 'dist/macos-notarization-recovery',
                                                         source_sha, '2026.8.2'])])
                if extensions and failure == 'hash-rejection':
                    self.assertEqual(result.returncode, 19)
                if not extensions or failure == 'no-resume-interface':
                    self.assertFalse(calls.exists())

    def test_native_runtime_is_built_before_tests_and_source_bound(self):
        source = workflow('openclaw-macos-validate.yml')
        name = 'Prepare exact-source native test runtime'
        self.assertIn(f'      - name: {name}\n', source)
        self.assertLess(source.index('name: Install dependencies'), source.index(f'name: {name}'))
        self.assertLess(source.index(f'name: {name}'), source.index('name: Swift test'))
        self.assertIn('working-directory: source', step_source(source, name))
        for failure in ['', 'build', 'pack', 'restore']:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                stub = root / 'pnpm'
                stub.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
phase = 'build' if pathlib.Path(sys.argv[0]).name == 'pnpm' else args[1]
with open('calls', 'a') as output:
    output.write(json.dumps(args) + '\\n')
if phase == os.environ['FAIL_PHASE']:
    sys.exit(23)
if phase == 'build':
    pathlib.Path('warm').touch()
else:
    assert pathlib.Path('warm').exists()
    assert args[0] == 'scripts/macos-native-runtime-artifact.mjs'
    assert args[3] == 'a' * 40
    if phase == 'restore':
        print(args[2] + '/bin')
''')
                stub.chmod(0o755)
                (root / 'node').symlink_to(stub)
                git = root / 'git'
                git.write_text('#!/bin/sh\nprintf "%s\\n" ' + 'a' * 40 + '\n')
                git.chmod(0o755)
                output = root / 'path'
                result = subprocess.run(['bash', '-c', step_script(source, name)], cwd=root,
                                        env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                 RUNNER_TEMP=td, GITHUB_PATH=str(output), FAIL_PHASE=failure),
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 23 if failure else 0, result.stderr)
                calls = [json.loads(line) for line in (root / 'calls').read_text().splitlines()]
                self.assertEqual(calls[0], ['build:ci-artifacts'])
                self.assertEqual(len(calls), {'build': 1, 'pack': 2}.get(failure, 3))
                if not failure:
                    self.assertTrue(output.read_text().strip().endswith('/bin'))
                else:
                    self.assertFalse(output.exists() and output.read_text().strip())

    def test_complete_isolated_suite_and_failure_propagation(self):
        source = workflow('openclaw-macos-validate.yml')
        # Cold source/runtime/Swift builds exhausted the old hour in run 44152104150.
        self.assertIn('    timeout-minutes: 120\n', source)
        script = step_script(source, 'Swift test')
        for name in ['Swift test', 'Capture validation provenance', 'Upload validation proof artifact']:
            header = step_source(source, name).split('        run:', 1)[0]
            self.assertNotIn('continue-on-error:', header)
            self.assertNotRegex(header, r'(?m)^        if:')  # Implicit success() only.
        # Build failure blocks tests; every built partition runs despite another
        # partition's failure/timeout, but no failure can produce validation proof.
        for failed_phase, exit_code, expected in [
            ('', 0, ['build', 'default', 'rendered', 'named']),
            ('build', 1, ['build']),
            ('default', 124, ['build', 'default', 'rendered', 'named']),
            ('rendered', 1, ['build', 'default', 'rendered', 'named']),
            ('named', 1, ['build', 'default', 'rendered', 'named']),
        ]:
            with self.subTest(failed_phase=failed_phase), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                stub = '#!/usr/bin/env python3\n' + (
                    'import json,os,sys\n'
                    'phase="build" if sys.argv[0].endswith("swift") else ("rendered" if sys.argv[-1]=="QuickChatCatalogPresentationTests" else sys.argv[2])\n'
                    'with open(os.environ["CALLS"],"a") as f: f.write(json.dumps({"phase":phase,"args":sys.argv[1:]})+"\\n")\n'
                    'sys.exit(int(os.environ["FAIL_CODE"]) if phase==os.environ["FAIL_PHASE"] else 0)\n'
                )
                for binary in ['swift', 'node']:
                    path = root / binary
                    path.write_text(stub)
                    path.chmod(0o755)
                env = dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                           CALLS=str(root / 'calls'), FAIL_PHASE=failed_phase, FAIL_CODE=str(exit_code))
                result = subprocess.run(['bash', '-c', script], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, exit_code, result.stderr)
                calls = [json.loads(line) for line in (root / 'calls').read_text().splitlines()]
                self.assertEqual([call['phase'] for call in calls], expected)
                for call in calls[1:]:
                    self.assertEqual(call['args'][0], 'scripts/test-macos-native.mts')
                    self.assertIn('--skip-build', call['args'])
                    self.assertIn('--no-parallel', call['args'])
                if len(calls) == 4:
                    self.assertEqual(calls[1]['args'][-2], '--skip')
                    self.assertEqual(calls[2]['args'][-2], '--filter')
                    self.assertEqual(calls[2]['args'][1], 'default')
                    self.assertEqual(calls[3]['args'][-2], '--filter')
                    # Launch profile is immutable: each fixture must run exactly once
                    # in the process that owns its defaults and lifecycle semantics.
                    for test, profile in [
                        ('AppStateIsolationTests/previewConstructor', 'named'),
                        ('ProfileChatPreferencesTests/testFullChatPreferencesBelongToNamedProfile', 'named'),
                        ('QuickChatCatalogPresentationTests/testRenderedPicker', 'rendered'),
                        ('WebChatModelPickerTests/testModelPicker', 'default'),
                    ]:
                        selected = [call['phase'] for call in calls[1:]
                                    if bool(re.search(call['args'][-1], test)) == (call['args'][-2] == '--filter')]
                        self.assertEqual(selected, [profile], test)

    def test_promotion_accepts_draft_or_public_release_with_release_token(self):
        source = workflow('openclaw-macos-publish.yml')
        name = 'Ensure matching GitHub release exists (draft or public)'
        release = dict(tagName='v2026.8.2', isDraft=True, url='https://example.invalid/release')
        self.assertNotIn('github.token', step_source(source, name))
        self.assertEqual(step_environment(source, name, {
            'steps.publisher_token.outputs.token': 'fixture-token', 'inputs.tag': 'v2026.8.2',
        }), {'GH_TOKEN': 'fixture-token', 'RELEASE_TAG': 'v2026.8.2'})
        for changes, exit_code, token, accepted in [({}, '0', 'fixture-token', True),
                ({'isDraft': False}, '0', 'fixture-token', True),
                ({'tagName': 'v2026.8.1'}, '0', 'fixture-token', False),
                ({}, '1', 'fixture-token', False), ({}, '0', '', False)]:
            with self.subTest(changes=changes, exit_code=exit_code, token=token), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                gh = root / 'gh'
                gh.write_text('#!/usr/bin/env python3\nimport os, sys, json\n'
                              'open(os.environ["CALLS"], "w").write(json.dumps(sys.argv[1:]))\n'
                              'print(os.environ["RELEASE_JSON"])\nsys.exit(int(os.environ["GH_EXIT"]))\n')
                gh.chmod(0o755)
                result = subprocess.run(['bash', '-c', step_script(source, name)], capture_output=True, text=True,
                                        env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                 CALLS=str(root / 'calls'), GH_TOKEN=token, GH_EXIT=exit_code,
                                                 RELEASE_TAG=release['tagName'], OPENCLAW_REPOSITORY='openclaw/openclaw',
                                                 RELEASE_JSON=json.dumps(release | changes)))
                self.assertEqual(result.returncode == 0, accepted, result.stderr)
                if token:
                    self.assertEqual(json.loads((root / 'calls').read_text()), [
                        'release', 'view', 'v2026.8.2', '--repo', 'openclaw/openclaw', '--json', 'tagName,isDraft,url'])
                else:
                    self.assertFalse((root / 'calls').exists())
                    self.assertIn('Missing macOS publisher installation token.', result.stderr)
                if accepted:
                    state = 'draft' if (release | changes)['isDraft'] else 'public'
                    self.assertIn(f'Attaching to {state} release {release["url"]}; the npm publisher flips it public.',
                                  result.stdout)

    def test_promotion_retries_transient_release_lookup_failures(self):
        source = workflow('openclaw-macos-publish.yml')
        name = 'Ensure matching GitHub release exists (draft or public)'
        release = dict(tagName='v2026.8.2', isDraft=True, url='https://example.invalid/release')
        for status, failures, attempts, accepted in [
                ('404', 1, 2, True), ('500', 1, 2, True), ('503', 5, 6, True),
                ('not-found', 1, 2, True), ('not-found', 6, 6, False),
                ('404', 6, 6, False), ('500', 7, 6, False),
                ('401', 1, 1, False), ('403', 1, 1, False),
                ('422', 1, 1, False), ('unknown', 1, 1, False)]:
            with self.subTest(status=status), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                gh = root / 'gh'
                gh.write_text('#!/usr/bin/env python3\nimport json,os,sys\n'
                              'attempts=os.environ["ATTEMPTS"]\n'
                              'attempt=int(open(attempts).read())+1 if os.path.exists(attempts) else 1\n'
                              'open(attempts,"w").write(str(attempt))\n'
                              'if attempt <= int(os.environ["FAILURES"]):\n'
                              ' print("release not found" if os.environ["GH_STATUS"] == "not-found" else f"gh: transient response (HTTP {os.environ[\'GH_STATUS\']})", file=sys.stderr); sys.exit(1)\n'
                              'print(os.environ["FIXTURE_RELEASE_JSON"])\n')
                gh.chmod(0o755)
                sleep = root / 'sleep'
                sleep.write_text('#!/bin/sh\nprintf "%s\\n" "$1" >> "$SLEEPS"\n')
                sleep.chmod(0o755)
                result = subprocess.run(['bash', '-c', step_script(source, name)], capture_output=True, text=True,
                                        env=dict(os.environ, PATH=f'{root}:{os.environ["PATH"]}',
                                                 GH_TOKEN='fixture-token', RELEASE_TAG='v2026.8.2', GH_STATUS=status,
                                                 FAILURES=str(failures),
                                                 OPENCLAW_REPOSITORY='openclaw/openclaw',
                                                 FIXTURE_RELEASE_JSON=json.dumps(release),
                                                 ATTEMPTS=str(root / 'attempts'), SLEEPS=str(root / 'sleeps')))
                self.assertEqual(result.returncode == 0, accepted, result.stderr)
                self.assertEqual((root / 'attempts').read_text(), str(attempts))
                if attempts > 1:
                    self.assertEqual((root / 'sleeps').read_text().splitlines(),
                                     ['10', '20', '30', '45', '60'][:attempts - 1])
                else:
                    self.assertFalse((root / 'sleeps').exists())
                if status == '401':
                    self.assertIn('refusing to retry an authentication failure', result.stderr)
                if not accepted and attempts == 6:
                    self.assertIn('remained unavailable after 6 attempts', result.stderr)
                self.assertIn('release not found' if status == 'not-found' else f'HTTP {status}', result.stderr)

    def test_preparation_needs_tag_but_release_page_only_for_promotion(self):
        publish = workflow('openclaw-macos-publish.yml')
        validate = workflow('openclaw-macos-validate.yml')
        build, promote = publish.split('  promote_release_artifacts:', 1)
        for preparation in [build, validate]:
            self.assertNotIn('gh release view', preparation)
            clone = step_script(preparation, 'Clone selected public source')
            self.assertIn('git -C source rev-parse --verify "refs/tags/${RELEASE_TAG}^{commit}"', clone)
        self.assertIn('gh release view', promote)
        self.assertIn('name: Ensure matching GitHub release exists (draft or public)', promote)
        self.assertIn("environment: ${{ !inputs.smoke_test_only && 'mac-release' || '' }}", build)
        self.assertIn('environment: mac-release', promote)
        self.assertIn('if: ${{ !inputs.preflight_only && !inputs.smoke_test_only }}', promote)


if __name__ == '__main__':
    unittest.main()
