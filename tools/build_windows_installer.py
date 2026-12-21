"""Build and verify a Windows installer locally or on a standard GitHub runner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import venv

ROOT = Path(__file__).resolve().parents[1]


def run(arguments, timeout=None):
    subprocess.run([str(value) for value in arguments],cwd=ROOT,check=True,timeout=timeout)


def check_application(executable, report):
    run([executable,'--self-test','--result',report],timeout=120)
    result = json.loads(report.read_text(encoding='utf-8'))
    if not result.get('ok') or len(result.get('checks',[]))!=5:
        raise RuntimeError(f'Application validation failed: {report}')
    return result


def build(use_current_environment=False):
    if sys.platform!='win32':
        raise SystemExit('Build on Windows, or use the Windows installer GitHub Actions workflow.')
    version_source = (ROOT/'financeflow/__init__.py').read_text(encoding='utf-8')
    version = re.search(r'__version__\s*=\s*[\'"]([0-9]+\.[0-9]+\.[0-9]+)[\'"]',version_source).group(1)
    output = ROOT/'artifacts'
    output.mkdir(exist_ok=True)
    if use_current_environment:
        python = Path(sys.executable)
    else:
        environment = ROOT/'.buildenv'
        if not (environment/'Scripts/python.exe').exists():
            venv.EnvBuilder(with_pip=True).create(environment)
        python = environment/'Scripts/python.exe'
        run([python,'-m','pip','install','-r',ROOT/'requirements-build.txt'])
    run([python,'-m','PyInstaller','--clean','--noconfirm',ROOT/'FinanceFlow.spec'])
    packed = ROOT/'dist/FinanceFlow/FinanceFlow.exe'
    validation = {'packaged':check_application(packed,output/'packaged-validation.json')}
    compiler = shutil.which('ISCC.exe')
    if compiler is None:
        compiler = str(Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Inno Setup 6/ISCC.exe')
    if not Path(compiler).is_file():
        raise SystemExit('Install Inno Setup 6 from https://jrsoftware.org/inno-setup, then retry.')
    run([compiler,f'/DAppVersion={version}',ROOT/'installer/FinanceFlow.iss'])
    installer = output/f'FinanceFlow-Setup-{version}.exe'
    if not installer.is_file():
        raise RuntimeError('Installer was not created')
    with tempfile.TemporaryDirectory(prefix='financeflow-install-test-') as temporary:
        destination = Path(temporary)/'FinanceFlow'
        log = output/'installer-validation.log'
        run([installer,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',
             f'/DIR={destination}',f'/LOG={log}'],timeout=180)
        validation['installed'] = check_application(destination/'FinanceFlow.exe',output/'installed-validation.json')
        # Verify upgrading an existing installation preserves a file that is not owned by Setup.
        sentinel = destination/'upgrade-preservation-check.txt'
        sentinel.write_text('preserve',encoding='utf-8')
        run([installer,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',f'/DIR={destination}'],timeout=180)
        if sentinel.read_text(encoding='utf-8')!='preserve':
            raise RuntimeError('Upgrade removed an unowned file')
        validation['upgrade'] = check_application(destination/'FinanceFlow.exe',output/'upgraded-validation.json')
        run([destination/'unins000.exe','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART'],timeout=120)
        for _ in range(100):
            if not (destination/'FinanceFlow.exe').exists():
                break
            time.sleep(.2)
        if (destination/'FinanceFlow.exe').exists() or sentinel.read_text(encoding='utf-8')!='preserve':
            raise RuntimeError('Uninstall did not preserve unowned files or remove the application')
        validation['uninstall'] = True
    validation['version'] = version
    validation['installer'] = installer.name
    validation['source_commit'] = os.environ.get('GITHUB_SHA','local')
    (output/'windows-validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf-8')
    digest = hashlib.file_digest(installer.open('rb'),'sha256').hexdigest()
    (output/'SHA256SUMS.txt').write_text(f'{digest}  {installer.name}\n',encoding='utf-8')
    (output/'version.txt').write_text(version,encoding='utf-8')
    print(json.dumps(validation,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--use-current-environment',action='store_true')
    args = parser.parse_args()
    build(args.use_current_environment)
