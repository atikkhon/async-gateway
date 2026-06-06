import argparse
import asyncio

import uvicorn

from app.tester import run_tests


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")

    server_parser = subparsers.add_parser("server")
    server_parser.add_argument("--host", default="127.0.0.1")
    server_parser.add_argument("--port", default=8000, type=int)

    test_parser = subparsers.add_parser("test")
    test_parser.add_argument("--scenario", default="all")
    test_parser.add_argument("--repeats", default=10, type=int)
    test_parser.add_argument("--output", default="report")

    args = parser.parse_args()

    if args.command == "test":
        asyncio.run(run_tests(args.scenario, args.repeats, args.output))
    else:
        uvicorn.run("app.api:app", host=args.host, port=args.port, reload=True)


if __name__ == "__main__":
    main()
