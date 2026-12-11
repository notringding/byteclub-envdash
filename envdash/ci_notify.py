import os
import sys

from .api import ApiError
from .webex import send


def build_message(result, env=os.environ):
    passed = result == "SUCCESS"
    job = env.get("JOB_NAME", "Build")
    num = env.get("BUILD_NUMBER", "?")
    status = "PASSED" if passed else result
    lines = [
        f"**{job} #{num}: {status}**",
        f"- Branch: {env.get('GIT_BRANCH', 'unknown')}",
        f"- Commit: {env.get('GIT_COMMIT', '')[:7]} {env.get('COMMIT_MSG', '')}".rstrip(),
        f"- Pushed by: {env.get('COMMIT_AUTHOR', 'unknown')}",
    ]
    if env.get("BUILD_URL"):
        lines.append(f"- [Open in Jenkins]({env['BUILD_URL']})")
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    result = argv[0] if argv else "UNKNOWN"
    try:
        send(build_message(result))
    except ApiError as exc:
        print(f"Webex: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
