import argparse
from .store import project, save

parser = argparse.ArgumentParser()
parser.add_argument("name")
parser.add_argument("question")
args = parser.parse_args()
save(project(args.name) / "problem.json", {"question": args.question})
