# SPDX-License-Identifier: MIT
"""Install into a new virtual environment without changing host configuration."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("destination",type=Path)
    parser.add_argument("--wheelhouse",type=Path,help="Directory containing the RC6 wheel")
    parser.add_argument("--pip-wheel",type=Path,help="Optional verified pip 26.3 wheel for systems without ensurepip")
    args=parser.parse_args()
    if args.pip_wheel:
        bootstrap=args.pip_wheel.resolve()
        if (bootstrap.name!="pip-26.3-py3-none-any.whl" or not bootstrap.is_file()
                or hashlib.sha256(bootstrap.read_bytes()).hexdigest()!="f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13"):
            parser.error("expected the verified pip 26.3 universal wheel")
    if sys.version_info < (3,11,5):
        parser.error("Python 3.11.5 or newer required")
    dest=args.destination.absolute()
    if dest.exists() or dest.is_symlink():
        parser.error("use a new path; existing environments are never modified")
    if args.wheelhouse:
        wheel=args.wheelhouse.resolve()/"jobscout_agent_candidate-0.1.0rc6-py3-none-any.whl"
        if not wheel.is_file():
            parser.error("missing RC6 wheel in --wheelhouse")
        source=["--no-index","--find-links",str(wheel.parent),str(wheel)]
    else:
        source=[str(Path(__file__).resolve().parent)]
    try:
        dest.mkdir(mode=0o700,parents=True)
        venv.create(dest,with_pip=not args.pip_wheel)
        scripts=dest/("Scripts" if os.name=="nt" else "bin")
        python=scripts/("python.exe" if os.name=="nt" else "python")
        if args.pip_wheel:
            runner="import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('pip',run_name='__main__')"
            subprocess.run([str(python),"-I","-c",runner,str(bootstrap),"--isolated",
                            "install","--no-index","--no-cache-dir",str(bootstrap)],check=True)
        pip=[str(python),"-I","-m","pip","--isolated","--disable-pip-version-check"]
        subprocess.run([*pip,"install","--no-input",*source],check=True)
        subprocess.run([*pip,"check"],check=True)
        cli=scripts/("jobscout-agent.exe" if os.name=="nt" else "jobscout-agent")
        subprocess.run([str(cli),"--version"],check=True)
        print(cli)
        print(scripts/("jobscout-mcp.exe" if os.name=="nt" else "jobscout-mcp"))
    except (OSError,subprocess.CalledProcessError) as exc:
        parser.exit(2,f"Installation failed: {exc}. Check venv, ensurepip and wheel availability. Partial directory retained.\n")


if __name__=="__main__":
    main()
