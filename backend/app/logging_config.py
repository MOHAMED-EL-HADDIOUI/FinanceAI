import logging
import sys


def setup_logging():
    h=logging.StreamHandler(sys.stdout)
    h.setFormatter(logging.Formatter('{"level":"%(levelname)s","msg":"%(message)s"}'))
    logging.basicConfig(level=logging.INFO,handlers=[h])
    # never log secrets/document contents
    for n in ("httpx","httpcore"): logging.getLogger(n).setLevel(logging.WARNING)
setup_logging()
