import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).parent/'src'))
if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1] != '--self-test':
        from netscope.cli import main
        sys.exit(main())
    from netscope.ui import start
    sys.exit(start('--self-test' in sys.argv))
