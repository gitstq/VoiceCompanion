"""
VoiceCompanion CLI入口

支持通过 python -m voicecompanion 运行。
"""

import sys
from .cli import CLI


def main() -> int:
    """CLI主入口

    Returns:
        退出码
    """
    cli = CLI()
    return cli.run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
