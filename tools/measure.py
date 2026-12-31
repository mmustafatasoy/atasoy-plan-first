"""Compatibility wrapper around the packaged paired-trial reporter."""
import argparse
import sys
from pathlib import Path
if __package__ in ("",None):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from planfirst.usage import display, load_usage, summarize


def report(stream):
    return display(summarize(stream))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Eşleştirilmiş token ve başarı sonuçlarını karşılaştır.")
    parser.add_argument("csv", type=Path, help="model,task,run,mode,total_tokens,success")
    args = parser.parse_args(argv)
    try:
        print(display(load_usage(args.csv)))
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
